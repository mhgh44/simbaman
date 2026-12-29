const push=require('/opt/simba-tools/push-lib/node_modules/web-push'),fs=require('fs')
let s=''
process.stdin.on('data',d=>s+=d).on('end',async()=>{
try{
const item=JSON.parse(s),key=JSON.parse(fs.readFileSync('/var/lib/simba/webpush.json'))
const opts={TTL:3600,timeout:8500,vapidDetails:{subject:'https://simba.example.invalid/',publicKey:key.publicKey,privateKey:key.privateKey}}
const payload=JSON.stringify({id:item.id,notification_id:item.notification_id,text:item.text,uid:item.uid})
if(process.argv.includes('--dry')){push.generateRequestDetails(item.sub,payload,opts);console.log(200);return}
let r=await push.sendNotification(item.sub,payload,opts);console.log(r.statusCode)
}catch(e){if(process.argv.includes('--dry'))console.error(e.name,e.code);console.log(e.statusCode||0)}
})
