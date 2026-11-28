// Theme toggle behavior, extracted from the original standalone UI.
// Display preference only: no changes to scheduling or simulation state.
(function(){
  const root=document.documentElement;
  const button=document.getElementById('theme-toggle');
  const label=document.getElementById('theme-label');
  function apply(theme,save){
    const dark=theme==='dark';
    root.dataset.theme=dark?'dark':'light';
    label.textContent=dark?'Light mode':'Dark mode';
    button.setAttribute('aria-label',dark?'Switch to light mode':'Switch to dark mode');
    button.setAttribute('aria-pressed',String(dark));
    if(save){try{localStorage.setItem('greencluster-theme',root.dataset.theme)}catch(e){}}
  }
  apply(root.dataset.theme||'light',false);
  button.addEventListener('click',()=>apply(root.dataset.theme==='dark'?'light':'dark',true));
})();
