"""Small, deterministic expression language for Simba workbooks.

Syntax: {stable-field-id}, double/single quoted strings, decimals,
arithmetic, comparisons, AND/OR/NOT, and explicitly registered functions.
Never evaluates Python or interpolates a formula into SQL.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, DecimalException, localcontext
import json
import re
from zoneinfo import ZoneInfo

MAX_EXPR = 2048
MAX_TOKENS = 256
MAX_DEPTH = 32
MAX_STEPS = 4096
MAX_LIST = 500
MAX_TEXT = 8192
MAX_FORMULAS = 256
MAX_ABS = Decimal('1e100')
ID = re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
TOKEN = re.compile(r'''(?P<space>\s+)|(?P<ref>\{[A-Za-z0-9_-]{1,64}\})|(?P<num>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)|(?P<string>"(?:[^"\\\x00-\x1f]|\\["\\/bfnrt])*"|'(?:[^'\\\x00-\x1f]|\\['\\nrt])*')|(?P<word>[A-Za-z_][A-Za-z_0-9]*)|(?P<op><=|>=|!=|<>|==|[()+\-*/%^,<>=])''')
PREC = {'OR': 1, 'AND': 2, '=': 3, '==': 3, '<>': 3, '!=': 3,
        '<': 3, '<=': 3, '>': 3, '>=': 3, '+': 4, '-': 4,
        '*': 5, '/': 5, '%': 5, '^': 6}
ARITY = {'IF': (3,3), 'AND': (1,64), 'OR': (1,64), 'NOT': (1,1),
         'SUM': (0,64), 'AVG': (1,64), 'AVERAGE': (1,64), 'MIN': (1,64),
         'MAX': (1,64), 'COUNT': (0,64), 'COUNTA': (0,64),
         'CONCAT': (0,64), 'CONCATENATE': (0,64), 'UPPER': (1,1),
         'LOWER': (1,1), 'TRIM': (1,1), 'LEN': (1,1), 'LEFT': (2,2),
         'RIGHT': (2,2), 'MID': (3,3), 'ABS': (1,1), 'ROUND': (1,2),
         'DATE': (3,3), 'TODAY': (0,0), 'DATEADD': (2,2), 'DATEDIFF': (2,2),
         'DAYS': (2,2), 'YEAR': (1,1), 'MONTH': (1,1), 'DAY': (1,1),
         'ISBLANK': (1,1), 'COALESCE': (1,64)}

class FormulaError(ValueError):
    def __init__(self, code, message=''):
        self.code = code
        self.message = message or code
        super().__init__(self.message)

def fail(code, message=''):
    raise FormulaError(code, message)

def bounded_num(x):
    if not x.is_finite() or abs(x) > MAX_ABS:
        fail('#NUM!', 'Number exceeds formula limits')
    return x

def number(x):
    if x is None or x == '':
        return Decimal(0)
    if type(x) is bool:
        return Decimal(int(x))
    if type(x) not in (str,int,float,Decimal):
        fail('#VALUE!', 'A numeric value is required')
    if type(x) is str and (len(x)>128 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',x.strip())):
        fail('#VALUE!', 'A numeric value is required')
    try:
        return bounded_num(Decimal(str(x)))
    except DecimalException:
        fail('#NUM!', 'Invalid number')

def integer(x, low, high):
    n = number(x)
    if n != n.to_integral_value() or not low <= n <= high:
        fail('#NUM!', 'Integer exceeds permitted range')
    return int(n)

def bounded_text(x):
    if len(x) > MAX_TEXT:
        fail('#LIMIT!', 'Text output too long')
    return x

def scalar_text(x):
    if x is None:
        return ''
    if type(x) is bool:
        return 'TRUE' if x else 'FALSE'
    if type(x) in (str,int,float,Decimal):
        return bounded_text(str(x))
    if type(x) in (date,datetime):
        return x.isoformat()
    fail('#VALUE!', 'A text value is required')

def text(x):
    if isinstance(x, (tuple,list)):
        return bounded_text(', '.join(scalar_text(v) for v in x))
    return scalar_text(x)

def truth(x):
    if x is None or x == '':
        return False
    if isinstance(x, (list,tuple)):
        return bool(x)
    if type(x) is str:
        if x.strip().upper() in ('FALSE','NO','0'):
            return False
        return True
    return bool(x)

def date_value(x):
    if isinstance(x, datetime):
        return x.date()
    if type(x) is date:
        return x
    if not isinstance(x,str) or len(x) > 40:
        fail('#VALUE!', 'ISO date required')
    try:
        if len(x) == 10:
            return date.fromisoformat(x)
        return datetime.fromisoformat(x.replace('Z','+00:00')).date()
    except ValueError:
        fail('#VALUE!', 'Invalid date')

def normalize_input(x):
    if type(x) in (str,int,float,bool,Decimal,date,datetime) or x is None:
        if type(x) is str:
            return bounded_text(x)
        if type(x) in (int,float,Decimal):
            return number(x)
        return x
    if type(x) in (list,tuple):
        if len(x)>MAX_LIST:
            fail('#LIMIT!', 'Too many input values')
        if any(isinstance(v,(list,tuple,dict)) for v in x):
            fail('#VALUE!', 'Nested lists are unsupported')
        return [normalize_input(v) for v in x]
    fail('#VALUE!', 'Unsupported input value')

def json_value(x):
    if type(x) is Decimal:
        return int(x) if x == x.to_integral_value() else float(x)
    if type(x) in (date,datetime):
        return x.isoformat()
    if type(x) in (list,tuple):
        return [json_value(v) for v in x]
    return x

def tokenize(source):
    if not isinstance(source,str) or len(source)>MAX_EXPR:
        fail('#LIMIT!', 'Formula too long')
    source=source.strip()
    if source.startswith('='):
        source=source[1:].lstrip()
    if not source:
        fail('#PARSE!', 'Empty formula')
    out=[]; pos=0
    while pos < len(source):
        m=TOKEN.match(source,pos)
        if not m:
            fail('#PARSE!', 'Invalid token at %d' % pos)
        pos=m.end()
        if m.lastgroup != 'space':
            out.append((m.lastgroup,m.group()))
        if len(out)>MAX_TOKENS:
            fail('#LIMIT!', 'Too many formula tokens')
    out.append(('end',''))
    return out

@dataclass(frozen=True)
class CompiledFormula:
    source: str
    ast: tuple
    dependencies: frozenset

class Parser:
    def __init__(self, tokens):
        self.tokens=tokens; self.i=0; self.deps=set()
    def peek(self):
        return self.tokens[self.i]
    def take(self):
        t=self.peek()
        if t[0] != 'end':
            self.i+=1
        return t
    def accept(self, expected):
        if self.peek()[1].upper()==expected:
            self.take(); return True
        return False
    def expect(self, expected):
        if not self.accept(expected):
            fail('#PARSE!', 'Expected '+expected)
    def expr(self, min_prec=1, depth=0):
        if depth>MAX_DEPTH:
            fail('#LIMIT!', 'Expression nesting too deep')
        typ,s=self.take()
        if typ=='ref':
            ref=s[1:-1]
            self.deps.add(ref)
            node=('ref',ref)
        elif typ=='num':
            node=('const',number(s))
        elif typ=='string':
            if s.startswith('"'):
                try: v=json.loads(s)
                except ValueError: fail('#PARSE!', 'Invalid string')
            else:
                escapes={'n':'\n','r':'\r','t':'\t',"'":"'",'\\':'\\'}
                v=re.sub(r"\\(['\\nrt])",lambda m:escapes[m[1]],s[1:-1])
            node=('const',bounded_text(v))
        elif s in ('+','-'):
            node=('unary',s,self.expr(6,depth+1))
        elif typ=='word' and s.upper()=='NOT' and self.peek()[1]!='(':
            node=('unary','NOT',self.expr(3,depth+1))
        elif s=='(':
            node=self.expr(1,depth+1); self.expect(')')
        elif typ=='word':
            name=s.upper()
            if name in ('TRUE','FALSE','NULL','BLANK') and self.peek()[1]!='(':
                node=('const',True if name=='TRUE' else False if name=='FALSE' else None)
            else:
                if name not in ARITY:
                    fail('#NAME?', 'Unknown function '+name)
                self.expect('('); args=[]
                if not self.accept(')'):
                    while True:
                        args.append(self.expr(1,depth+1))
                        if self.accept(')'):break
                        self.expect(',')
                lo,hi=ARITY[name]
                if not lo<=len(args)<=hi:
                    fail('#ARG!', 'Wrong argument count for '+name)
                node=('call',name,tuple(args))
        else:
            fail('#PARSE!', 'Expected expression')
        while True:
            op=self.peek()[1].upper(); prec=PREC.get(op,0)
            if prec<min_prec:
                return node
            self.take()
            node=('binary',op,node,self.expr(prec+(op!='^'),depth+1))

def compile_formula(source, field_ids=None):
    """Compile and optionally validate field IDs; labels are never dependencies."""
    parser=Parser(tokenize(source)); tree=parser.expr()
    if parser.peek()[0]!='end':
        fail('#PARSE!', 'Unexpected token')
    if field_ids is not None and not parser.deps<=set(field_ids):
        fail('#REF!', 'Unknown field reference')
    return CompiledFormula(source,tree,frozenset(parser.deps))

class Evaluator:
    def __init__(self, values, today):
        self.values=values
        self.today=date_value(today) if today is not None else datetime.now(ZoneInfo('Asia/Tehran')).date()
        self.steps=0
    def spend(self, n=1):
        self.steps+=n
        if self.steps>MAX_STEPS:
            fail('#LIMIT!', 'Evaluation cost exceeded')
    def flatten(self, args):
        out=[]
        for a in args:
            values=a if isinstance(a,(list,tuple)) else [a]
            self.spend(len(values))
            if len(out)+len(values)>MAX_LIST:
                fail('#LIMIT!', 'Too many aggregate values')
            out.extend(values)
        return out
    def run(self, n, depth=0):
        self.spend()
        if depth>MAX_DEPTH*2:
            fail('#LIMIT!', 'Evaluation nesting too deep')
        visit=lambda x:self.run(x,depth+1)
        k=n[0]
        if k=='const':
            return n[1]
        if k=='ref':
            if n[1] not in self.values:
                fail('#REF!', 'Unknown field reference')
            return normalize_input(self.values[n[1]])
        if k=='unary':
            a=visit(n[2])
            return not truth(a) if n[1]=='NOT' else bounded_num(number(a)*(1 if n[1]=='+' else -1))
        if k=='binary':
            op=n[1]; a=visit(n[2])
            if op=='AND': return truth(a) and truth(visit(n[3]))
            if op=='OR': return truth(a) or truth(visit(n[3]))
            b=visit(n[3])
            if op in ('=','==','<>','!=','<','<=','>','>='):
                # Numeric strings compare as numeric when both sides convert;
                # otherwise compare textual or homogeneous date values.
                try: x,y=number(a),number(b)
                except FormulaError:
                    x,y=scalar_text(a),scalar_text(b)
                if op in ('=','=='):return x==y
                if op in ('<>','!='):return x!=y
                if op=='<':return x<y
                if op=='<=':return x<=y
                if op=='>':return x>y
                return x>=y
            a,b=number(a),number(b)
            if op=='+':return bounded_num(a+b)
            if op=='-':return bounded_num(a-b)
            if op=='*':return bounded_num(a*b)
            if op in ('/','%'):
                if not b: fail('#DIV/0!', 'Division by zero')
                return bounded_num(a/b if op=='/' else a%b)
            if op=='^':
                exp=integer(b,-100,100)
                if a==0 and exp<0:fail('#DIV/0!','Division by zero')
                return bounded_num(a**exp)
        if k!='call':
            fail('#PARSE!', 'Invalid expression tree')
        op=n[1]; args=n[2]
        if op=='IF':return visit(args[1] if truth(visit(args[0])) else args[2])
        if op=='AND':return all(truth(visit(x)) for x in args)
        if op=='OR':return any(truth(visit(x)) for x in args)
        if op=='NOT':return not truth(visit(args[0]))
        if op=='COALESCE':
            for e in args:
                v=visit(e)
                if v is not None and v!='':return v
            return None
        a=[visit(x) for x in args]
        if op=='ISBLANK':return a[0] is None or a[0]==''
        if op in ('SUM','AVG','AVERAGE','MIN','MAX','COUNT','COUNTA'):
            vals=[x for x in self.flatten(a) if x is not None and x!='']
            if op in ('COUNT','COUNTA'):return Decimal(len(vals))
            vals=[number(x) for x in vals]
            if op=='SUM':return bounded_num(sum(vals,Decimal(0)))
            if not vals:
                if op in ('AVG','AVERAGE'):fail('#DIV/0!', 'No numeric values')
                return None
            if op in ('AVG','AVERAGE'):return bounded_num(sum(vals,Decimal(0))/len(vals))
            return min(vals) if op=='MIN' else max(vals)
        if op in ('CONCAT','CONCATENATE'):
            # Avoid building an unbounded intermediate string.
            out=''
            for v in self.flatten(a):out=bounded_text(out+scalar_text(v))
            return out
        if op=='UPPER':return bounded_text(text(a[0]).upper())
        if op=='LOWER':return bounded_text(text(a[0]).lower())
        if op=='TRIM':return text(a[0]).strip()
        if op=='LEN':return Decimal(len(text(a[0])))
        if op=='LEFT':return text(a[0])[:integer(a[1],0,MAX_TEXT)]
        if op=='RIGHT':
            i=integer(a[1],0,MAX_TEXT)
            return text(a[0])[-i:] if i else ''
        if op=='MID':
            i=integer(a[1],1,MAX_TEXT)-1
            return text(a[0])[i:i+integer(a[2],0,MAX_TEXT)]
        if op=='ABS':return abs(number(a[0]))
        if op=='ROUND':
            places=integer(a[1],-20,20) if len(a)>1 else 0
            return bounded_num(round(number(a[0]),places))
        if op=='TODAY':return self.today
        if op=='DATE':return date(integer(a[0],1,9999),integer(a[1],1,12),integer(a[2],1,31))
        if op=='DATEADD':return date_value(a[0])+timedelta(days=integer(a[1],-365000,365000))
        if op=='DATEDIFF':return Decimal((date_value(a[1])-date_value(a[0])).days)
        if op=='DAYS':return Decimal((date_value(a[0])-date_value(a[1])).days)
        if op in ('YEAR','MONTH','DAY'):return Decimal(getattr(date_value(a[0]),op.lower()))
        fail('#NAME?', 'Unknown function')

def evaluate(compiled_or_source, values, today=None):
    """Evaluate one formula and return a JSON-compatible scalar or bounded list."""
    compiled=compiled_or_source if isinstance(compiled_or_source,CompiledFormula) else compile_formula(compiled_or_source)
    try:
        with localcontext() as ctx:
            ctx.prec=40; ctx.Emax=128; ctx.Emin=-128
            return json_value(Evaluator(values,today).run(compiled.ast))
    except FormulaError:raise
    except DecimalException:fail('#NUM!', 'Numeric operation failed')
    except (ValueError,TypeError,OverflowError):fail('#VALUE!', 'Invalid formula value')
    except RecursionError:fail('#LIMIT!', 'Evaluation nesting too deep')

def calculate_row(formulas, values, today=None):
    """Return one deterministic result per formula; errors propagate to dependents.

    Stable IDs are the dependency keys. All declared references (including an
    unused IF branch) participate in cycle detection; formula fields are never
    read from their previously stored values.
    """
    if len(formulas)>MAX_FORMULAS:
        fail('#LIMIT!', 'Too many formula fields')
    known=set(formulas)|set(values)
    compiled={}; results={}; active=set(); cache=dict(values)
    for fid, source in formulas.items():
        try:
            if not ID.fullmatch(fid):fail('#REF!', 'Invalid field ID')
            compiled[fid]=compile_formula(source,known)
        except FormulaError as e:
            results[fid]={'value':None,'error':e.code}
    def visit(fid, depth=0):
        if fid in active:fail('#CYCLE!', 'Circular formula reference')
        if fid in results:
            if results[fid]['error']:fail(results[fid]['error'])
            return results[fid]['value']
        if depth>MAX_DEPTH:fail('#LIMIT!', 'Formula dependency depth exceeded')
        active.add(fid)
        try:
            for dep in sorted(compiled[fid].dependencies):
                if dep in formulas:
                    cache[dep]=visit(dep,depth+1)
            value=evaluate(compiled[fid],cache,today)
            cache[fid]=value
            results[fid]={'value':value,'error':None}
            return value
        except FormulaError as e:
            results[fid]={'value':None,'error':e.code}
            raise
        finally:
            active.discard(fid)
    for fid in formulas:
        try:visit(fid)
        except FormulaError:pass
    return results
