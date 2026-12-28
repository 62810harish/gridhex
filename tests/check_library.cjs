const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm')
const html=fs.readFileSync(require('node:path').join(__dirname,'..','GridHex ECC Library.html'),'utf8')
const idList=Array.from(html.matchAll(/\bid="([^"]+)"/g)).map(m=>m[1])
const store={}
function element(){return {value:'',dataset:{},classList:{toggle(){}},children:[],append(...args){this.children.push(...args)},get firstElementChild(){return this.children[0]},replaceChildren(){this.children=[]},click(){return this.onclick()},select(){}}}
for(const key of idList)store[key]=element()
let captured=''
const context={document:{createElement:element,createTextNode:v=>v,getElementById:k=>store[k],querySelectorAll:()=>[...store.matches.children,...store.shortcuts.children]},navigator:{clipboard:{writeText(t){captured=t}}},encodeURIComponent}
const js=html.split('<script>')[1].split('</script>')[0]
vm.runInNewContext(js,context,{timeout:3000})
assert.equal(store.matches.children.length,622)
for(const b of store.shortcuts.children){
 b.click()
 assert.ok(store.source.href.startsWith('https://github.com/affaan-m/ECC/blob/'))
 assert.equal(store.matches.children[0].dataset.id,b.dataset.id)
 assert.ok(store.task.value.length>40)
 store.chat.click();assert.ok(captured.includes(store.source.href))
 store.codex.click();assert.ok(captured.includes('$gridhex-ecc')&&captured.includes(b.dataset.id))
}
store.task.value="My own brief";store.shortcuts.children[0].click();assert.equal(store.task.value,'My own brief')
store.search.value='blender motion';store.search.oninput();assert.equal(store.matches.children[0].dataset.id,'skill/blender-motion-state-inspection')
store.search.value='';store.kind.value='agent';store.kind.onchange();assert.equal(store.matches.children.length,72)
store.kind.value='command';store.kind.onchange();assert.equal(store.matches.children.length,99)
store.kind.value='rule';store.kind.onchange();assert.equal(store.matches.children.length,122)
store.kind.value='skill';store.kind.onchange();assert.equal(store.matches.children.length,329)
console.log('PASS offline interface logic, 6 starter prompts, 4 filters and copy text for both targets')

// V2. Confirm the same vocabulary is used in search, prompt preview and copy.
const search = q => {store.search.value=q;store.search.oninput();return store.matches.children[0]?.dataset.id}
store.kind.value=''
store.task.value=''
for(const [q,id] of [['review TS code','agent/typescript-reviewer'],['watermark crop','skill/video-editing'],
 ['my armature wrist goes through the book','skill/blender-motion-state-inspection'],
 ['skill/python-testing','skill/python-testing'],['audit a Python pull request','agent/python-reviewer']]){
 assert.equal(search(q),id)
 assert.ok(store.out.value.includes(q))
 assert.equal(store.chat.disabled,false)
}
const last=captured
assert.equal(search('zzzqvxynonsense'),undefined)
assert.equal(store.out.value,'')
assert.equal(store.chat.disabled,true)
store.chat.click();assert.equal(captured,last)
assert.doesNotThrow(()=>search('constructor'))
assert.equal(search('blender'),'skill/blender-motion-state-inspection')
store.task.value='My editorial brief';store.task.oninput();search('voice music')
assert.ok(store.out.value.includes('My editorial brief'))
console.log('PASS V2 natural language search, prompt preservation and empty-result clearing')
