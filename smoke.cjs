const fs=require('fs'),assert=require('assert')
class E {
 constructor(){this.selectedIndex=0;this.children=[];this.style={}}
 append(...a){this.children.push(...a)}
 add(a){if(!this.children.length)this.value=a.value;this.append(a)}
 replaceChildren(){this.children=[]}
 insertRow(){let a=new E();this.append(a);return a}
 insertCell(){return this.insertRow()}
}
global.Option=class {constructor(s,v){this.value=v}}
const nodes={}
global.document={getElementById:id=>nodes[id]??=new E(),createElement:()=>new E()}
eval(fs.readFileSync("ExoValidate-RV.html","utf8").split('<script>')[1].split('</script>')[0])
for(let s of nodes.star.children){
 nodes.star.value=s.value
 for(let i=0;i<3;i++){
 nodes.noise.selectedIndex=i;nodes.star.onchange();assert.equal(nodes.levels.children.length,2)
 }}
nodes.suite.selectedIndex=1;nodes.suite.onchange()
nodes.upload.onchange({target:{files:[{text:async()=>fs.readFileSync("sample-output.json","utf8")}]}}).then(()=>{assert.equal(nodes.error.textContent,'Loaded');console.log('75 scenarios and local load OK')})
