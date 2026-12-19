const fs=require('node:fs'),path=require('node:path');
const read=p=>fs.readFileSync(path.resolve(__dirname,'..',p),'utf8');
const files={STYLE:'src/style.css',ENGINE:'src/engine.js',FORECAST:'src/forecast.js',WEIGHTS:'examples/forecast.json',APP:'src/app.js'};
const html=read('src/layout.html').replace(/\/\*(\w+)\*\//g,(_,key)=>read(files[key]));
fs.writeFileSync(path.resolve(__dirname,'..','index.html'),html);
