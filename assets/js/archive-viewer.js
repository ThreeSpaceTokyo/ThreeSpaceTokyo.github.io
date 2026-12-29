(()=>{
 const links=[...document.querySelectorAll('.thumbs a')], box=document.querySelector('dialog.viewer')
 const img=box.querySelector('img'),src=box.querySelector('a'),count=box.querySelector('small')
 let current=0
 function show(index){
  current=(index+links.length)%links.length
  const a=links[current]
  img.src=a.href
  img.alt=a.getAttribute('aria-label')
  src.href=a.dataset.source
  src.textContent=a.dataset.author
  count.textContent=[(current+1)+' / '+links.length,a.dataset.credit].filter(Boolean).join('  ·  ')
  if(!box.open)box.showModal()
 }
 links.forEach((a,i)=>a.addEventListener('click',e=>{
   if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return
   e.preventDefault()
   show(i)
 }))
 box.querySelector('.exit').onclick=()=>box.close()
 box.querySelector('.prev').onclick=()=>show(current-1)
 box.querySelector('.next').onclick=()=>show(current+1)
 box.onclick=e=>{if(e.target===box)box.close()}
 box.onkeydown=e=>{
  if(e.key==='ArrowLeft')show(current-1)
  if(e.key==='ArrowRight')show(current+1)
 }
 if(links.length<2)box.querySelectorAll('.prev,.next').forEach(b=>b.style.visibility='hidden')
})()
