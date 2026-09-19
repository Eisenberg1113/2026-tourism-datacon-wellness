const slides=[...document.querySelectorAll('.hero-photo')];
const count=document.getElementById('photo-count');
let current=0;
function show(index){
  current=(index+slides.length)%slides.length;
  slides.forEach((slide,i)=>slide.classList.toggle('active',i===current));
  count.textContent=`${String(current+1).padStart(2,'0')} / ${String(slides.length).padStart(2,'0')}`;
}
let timer;
let firstReady=slides[0].complete&&slides[0].naturalWidth>0;
function restartTimer(){
  clearInterval(timer);
  if(firstReady&&!document.hidden) timer=setInterval(()=>show(current+1),3000);
}
document.getElementById('photo-prev').addEventListener('click',()=>{show(current-1);restartTimer();});
document.getElementById('photo-next').addEventListener('click',()=>{show(current+1);restartTimer();});
document.addEventListener('visibilitychange',restartTimer);
restartTimer();

if(!firstReady){
  const ready=()=>{firstReady=true;restartTimer();};
  slides[0].addEventListener('load',ready,{once:true});
  slides[0].addEventListener('error',()=>{show(1);ready();},{once:true});
}
