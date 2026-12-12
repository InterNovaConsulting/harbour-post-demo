// Inlines core.js into the demo page and copies it for Apps Script.
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const core=fs.readFileSync(path.join(__dirname,'core.js'),'utf8');
const tpl=fs.readFileSync(path.join(__dirname,'template.html'),'utf8');
fs.writeFileSync(path.join(root,'docs','index.html'),tpl.replace('/*__CORE__*/',()=>core));
fs.writeFileSync(path.join(root,'src','Checks.gs'),'// Copied from build/core.js by build/build.js. Do not edit here.\n'+core);
fs.writeFileSync(path.join(root,'src','Checks.html'),'<script>\n'+core+'\n</script>\n');
// docs/ must be self-contained for GitHub Pages: copy assets beside index.html.
const cp=(a,b)=>{fs.mkdirSync(b,{recursive:true});fs.readdirSync(a,{withFileTypes:true}).forEach(e=>e.isDirectory()?cp(path.join(a,e.name),path.join(b,e.name)):fs.copyFileSync(path.join(a,e.name),path.join(b,e.name)))};
cp(path.join(root,'assets'),path.join(root,'docs','assets'));
console.log('built');
