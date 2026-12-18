const fs=require("fs"),validator=require("gltf-validator")
async function check(){
 for(const n of ["Banco","Kael","Gilda"]){
 const r=await validator.validateBytes(new Uint8Array(fs.readFileSync("export/"+n+".glb")),{uri:n+".glb",maxIssues:20000})
 fs.writeFileSync("proof/"+n+"-khronos.json",JSON.stringify(r,null,2))
 console.log(n,r.issues.numErrors,r.issues.numWarnings,[...new Set(r.issues.messages.map(x=>x.code))])
 if(r.issues.numErrors)process.exitCode=1
 }}
check()
