(function(){
  var btn=document.querySelector('.menu-btn'),nav=document.getElementById('nav');
  if(btn&&nav){
    btn.addEventListener('click',function(){var o=nav.classList.toggle('open');btn.setAttribute('aria-expanded',o);btn.setAttribute('aria-label',o?'메뉴 닫기':'메뉴 열기');});
    nav.addEventListener('click',function(e){if(e.target.tagName==='A'){nav.classList.remove('open');btn.setAttribute('aria-expanded','false');}});
  }
  // 히어로 메시지 순환: 하나씩 나오고 들어가기를 반복
  var card=document.querySelector('.hero-card'),slides=[].slice.call(document.querySelectorAll('.slide')),dots=[].slice.call(document.querySelectorAll('.dot'));
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(slides.length>1&&!reduce){
    var DUR=5000,i=0,t=null,paused=false;card.style.setProperty('--dur',DUR+'ms');
    function show(n){
      var cur=slides[i];cur.classList.remove('on');cur.classList.add('out');cur.setAttribute('aria-hidden','true');dots[i].classList.remove('on');
      setTimeout(function(){cur.classList.remove('out')},900);
      i=(n+slides.length)%slides.length;
      slides[i].classList.add('on');slides[i].setAttribute('aria-hidden','false');
      var d=dots[i];d.classList.remove('on');void d.offsetWidth;d.classList.add('on');
      plan();
    }
    function plan(){clearTimeout(t);if(!paused)t=setTimeout(function(){show(i+1)},DUR);}
    dots.forEach(function(d,n){d.addEventListener('click',function(){if(n!==i)show(n)})});
    card.addEventListener('mouseenter',function(){paused=true;card.classList.add('paused');clearTimeout(t)});
    card.addEventListener('mouseleave',function(){paused=false;card.classList.remove('paused');var d=dots[i];d.classList.remove('on');void d.offsetWidth;d.classList.add('on');plan()});
    document.addEventListener('visibilitychange',function(){if(document.hidden)clearTimeout(t);else plan()});
    plan();
  }
  var els=document.querySelectorAll('.reveal');
  if(!('IntersectionObserver' in window)){els.forEach(function(el){el.classList.add('in')});return;}
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}})},{threshold:.12});
  els.forEach(function(el){io.observe(el)});
})();
