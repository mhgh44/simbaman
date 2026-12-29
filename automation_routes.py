import automation_engine as engine
ROUTES={'/automation'}
def handle(h,c,u,path,d):
    if h.command=='GET':return h.send(engine.overview(c,u))
    if h.command!='POST':return h.send(None,405)
    op=d.get('op')
    if op=='save':out=engine.save(c,u,d,d.get('id'))
    elif op=='dry':out=engine.detailed_dry(c,u,d['id'],d.get('task'),d.get('record'))
    else:out=engine.control(c,u,d['id'],op,d)
    c.commit()
    return h.send(out)
