import{readFileSync as c,writeFileSync as t}from"node:fs";var[i,s]=process.argv.slice(2),{steps:o,message:n}=JSON.parse(Buffer.from(process.env.GTB_SEQUENCE,"base64").toString());if(i==="todo"){let r=c(s,"utf8").split(/\r?\n/).filter(e=>e&&!e.startsWith("#")).map(e=>/^pick ([a-f0-9]+)(?: |$)/.exec(e)?.[1]);if(r.length!==o.length||r.some(e=>!e||!o.some(a=>a.oid.startsWith(e))))throw Error("提交序列已改变");t(s,o.map(e=>e.mode+" "+e.oid).join(`
`)+`
`)}else if(i==="message"&&n)t(s,n+`
`);else throw Error("不支持的编辑请求");
