function reveal(){
  const row=document.getElementById(location.hash.slice(1));
  const group=row?.closest('details');
  if(group){group.open=true;row.scrollIntoView({block:'center'});}
}
reveal();
window.addEventListener('hashchange',reveal);
