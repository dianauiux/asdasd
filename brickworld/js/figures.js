/* Brickworld figures: settings, FIGURES and SITES. No rendering code here. */
/* =====================================================================
   1. SETTINGS
   Units: 1 = one stud. A brick is H tall. +Z faces the visitor.
   ===================================================================== */
export const H = 1.2;
export const C = {                       // brick colours, one letter each
  r:'#e0362c', o:'#ff8a1f', y:'#ffc91f', g:'#2fa84f', l:'#8fd14a', d:'#1c6b3a',
  b:'#1f74d1', s:'#7cc8f0', n:'#24408e', w:'#fbfaf5', a:'#aeb6bd', k:'#30343b',
  t:'#e6cc93', m:'#8a5230', p:'#ff8fb8', v:'#7b4fc4',
  L:'#ffe27a', F:'#ff9d2e'        // capital letters glow (windows, fire)
};
export const FLIGHT = {out:.75, in:1.0, layer:.055, jitter:.35};   // seconds
export const IDLE_AFTER = 5;             // seconds without a pointer before it plays by itself
/* =====================================================================
   2. FIGURES  - draw in cells: x right, y up, z towards the visitor
   ===================================================================== */
export class Cells{
  constructor(){this.m=new Map()}
  set(x,y,z,c){x=Math.round(x);y=Math.round(y);z=Math.round(z);const k=x+','+y+','+z;c?this.m.set(k,c):this.m.delete(k);return this}
  /* centred on x and z, standing on y */
  box(x,y,z,w,h,d,c){const X=Math.round(x-(w-1)/2),Z=Math.round(z-(d-1)/2);for(let i=0;i<w;i++)for(let j=0;j<h;j++)for(let k=0;k<d;k++)this.set(X+i,y+j,Z+k,c);return this}
  ball(x,y,z,a,b,e,c){for(let i=-Math.ceil(a);i<=a;i++)for(let j=-Math.ceil(b);j<=b;j++)for(let k=-Math.ceil(e);k<=e;k++)if((i/a)**2+(j/b)**2+(k/e)**2<=1.02)this.set(x+i,y+j,z+k,c);return this}
  disc(x,z,r,y,h,c){for(let i=-Math.ceil(r);i<=r;i++)for(let k=-Math.ceil(r);k<=r;k++)if(i*i+k*k<=r*r+.3)for(let j=0;j<h;j++)this.set(x+i,y+j,z+k,c);return this}
}
export const FIGURES = {
  Castle(f){
    f.box(0,0,0,13,5,13,'t').box(0,0,0,9,5,9,null);
    for(let i=-6;i<=6;i+=2)for(const s of[-6,6]){f.set(i,5,s,'t');f.set(s,5,i,'t')}
    f.box(0,0,0,7,9,7,'w').box(0,9,0,9,1,9,'t');
    [4,3,2,1].forEach((r,i)=>f.box(0,10+i,0,r*2-1,1,r*2-1,'b'));
    f.box(0,14,0,1,2,1,'k').box(1,15,0,2,1,1,'y');
    for(const x of[-2,0,2])f.box(x,6,3,1,2,1,'L');
    for(const x of[-6,6])for(const z of[-6,6]){
      f.disc(x,z,2,0,8,'w').disc(x,z,2.3,8,1,'t');
      f.disc(x,z,2,9,1,'r').disc(x,z,1.4,10,1,'r').disc(x,z,1,11,1,'r').set(x,12,z,'r').set(x,13,z,'y');
      if(z>0)f.set(x,5,z+2,'L');
    }
    f.box(0,0,6,5,6,1,'a').box(0,0,6,3,4,1,'m').set(0,4,6,'m').box(0,0,7,3,1,2,'m');
  },
  Dragon(f){
    f.ball(0,4,-1,3.4,3,5,'g').ball(0,3,0,2.4,2.4,4.6,'l');
    for(const x of[-3,3])for(const z of[-4,2])f.box(x,0,z,2,4,2,'g').box(x,0,z+1,2,1,2,'y');
    for(let i=0;i<6;i++)f.box(0,5+i,3+i*.5,3,1,3,'g').box(0,5+i,4.5+i*.5,1,1,1,'l');
    f.box(0,11,6,5,3,4,'g').box(0,11,9,3,2,3,'g').box(0,10,8,3,1,4,'l');
    f.set(-1,12,10,'k').set(1,12,10,'k');
    for(const x of[-2,2])f.box(x,13,7,1,1,1,'w').set(x,13,8,'k').box(x,14,5,1,2,1,'y');
    f.box(0,10,11,1,1,2,'F').box(0,10,13,3,2,1,'F');
    for(let i=0;i<9;i++)f.box(Math.round(Math.sin(i/3)*3),Math.max(1,4-Math.floor(i/2)),-6-i*.8,i<4?3:i<7?2:1,i<4?2:1,2,'g');
    f.box(2,1,-14,3,1,1,'y');
    for(let z=-5;z<=2;z+=2)f.box(0,7,z,1,1,1,'y');
    const top=[8,10,12,13,13,12,11,9],low=[6,6,7,8,7,9,8,8];   // bat wings, open to the visitor
    for(const s of[-1,1])top.forEach((t,i)=>f.box(s*(3+i),low[i],-2,1,t-low[i],1,i%3==2?'y':'r').set(s*(3+i),t,-2,'g'));
  },
  Rocket(f){
    f.box(0,0,0,9,1,9,'a').disc(0,0,2,1,1,'F').disc(0,0,1.4,2,1,'F');
    f.disc(0,0,2.3,3,10,'w').disc(0,0,2.3,4,1,'r').disc(0,0,2.3,11,1,'r');
    f.disc(0,0,2,13,1,'r').disc(0,0,1.4,14,1,'r').disc(0,0,1,15,1,'r').box(0,16,0,1,2,1,'r');
    f.box(0,8,2,3,3,1,'b').set(0,9,2,'s');
    for(const s of[-1,1]){f.box(s*3,2,0,1,5,1,'r').box(s*4,1,0,1,4,1,'r').box(0,2,s*3,1,5,1,'r').box(0,1,s*4,1,4,1,'r')}
  },
  Robot(f){
    for(const s of[-1,1]){f.box(s*2,0,1,3,1,4,'k').box(s*2,1,0,2,4,2,'a').box(s*5,5,0,2,5,2,'a').box(s*5,4,1,2,1,3,'o').box(s*5,10,0,2,1,2,'o')}
    f.box(0,5,0,7,6,4,'b').box(0,7,2,5,3,1,'k').set(-1,8,2,'L').set(1,8,2,'F').set(0,9,2,'l');
    f.box(0,11,0,3,1,2,'k').box(0,12,0,6,4,5,'a');
    f.box(-1,13,2,2,2,1,'k').box(2,13,2,2,2,1,'k').set(-1,14,2,'L').set(2,14,2,'L');
    f.box(0,16,0,1,2,1,'k').set(0,18,0,'F');
  },
  Lighthouse(f){
    f.ball(0,0,0,4.6,1.6,4.6,'a').ball(3,0,2,2,1,2,'k');
    for(let i=0;i<11;i++)f.disc(0,0,i<4?2.8:i<8?2.3:2,1+i,1,(i>>1)%2?'r':'w');
    f.box(0,1,3,1,2,1,'m').disc(0,0,3,12,1,'k').disc(0,0,1.4,13,2,'L').disc(0,0,2,15,1,'r').disc(0,0,1,16,1,'r').set(0,17,0,'y');
  },
  Ship(f){
    [[7,3],[9,4],[11,5]].forEach(([l,w],i)=>f.box(0,i,0,l,1,w,i==1?'w':'m'));
    f.box(0,2,0,9,1,3,'t').box(-5,3,0,2,2,5,'m').box(6,3,0,2,1,1,'m').box(-5,5,0,1,1,3,'L');
    f.box(0,3,0,1,12,1,'m');
    for(let j=0;j<7;j++)f.box(j%6?1:0,5+j,1,j<1||j>5?5:7,1,1,j%2?'r':'w');
    f.box(-1,15,0,3,1,1,'y');
  },
  House(f){
    f.box(0,0,0,9,5,7,'y').box(0,1,0,7,4,5,null).box(0,0,3,1,3,1,'m').box(-3,2,3,2,2,1,'L').box(3,2,3,2,2,1,'L').box(4,2,0,1,2,2,'L');
    for(let i=0;i<5;i++)f.box(0,5+i,0,11,1,9-i*2,'r');
    for(const x of[-4,4])for(let i=0;i<4;i++)f.box(x,5+i,0,1,1,7-i*2,'y');
    f.box(3,8,-2,2,4,2,'a').box(0,0,4,3,1,1,'a');
    for(const x of[-4,4])f.set(x,0,4,'g').set(x,1,4,'p');
  },
  Elephant(f){
    for(const x of[-2,2])for(const z of[-3,2])f.box(x,0,z,2,4,2,'a').box(x,0,z+1,2,1,1,'w');
    f.ball(0,6,-1,3.4,3,4.4,'a').ball(0,8,4,2.6,2.6,2.3,'a');
    for(const s of[-1,1])f.box(s*4,7,3,2,4,1,'a').box(s*5,7,3,1,3,1,'p').set(s*2,9,6,'k').box(s*2,6,6,1,1,2,'w');
    f.box(0,5,7,1,4,1,'a').box(0,3,7,1,2,1,'a').box(0,3,8,1,1,2,'a').box(0,5,-6,1,2,1,'k');
    f.box(0,9,-1,5,1,4,'r').box(0,10,-1,3,1,2,'y');
  },
  'Apple tree'(f){
    f.box(0,0,0,3,1,3,'m').box(0,0,0,2,7,2,'m');
    f.ball(0,9,0,4.4,3.4,4.4,'g').ball(-1,12,0,3,2.6,3,'l').ball(3,8,2,2,1.6,2,'l');
    [[3,10,3],[-3,9,3],[0,8,4],[4,9,0],[1,12,3],[-4,10,1]].forEach(a=>f.set(...a,'r'));
    f.set(3,0,2,'r').set(-3,0,3,'r');
  },
  Giraffe(f){
    for(const x of[-1,1])for(const z of[-3,2])f.box(x,0,z,1,6,1,'y').set(x,0,z,'m');
    f.box(0,6,0,3,3,7,'y').box(0,8,3,3,7,2,'y').box(0,15,4,3,2,4,'y').box(0,15,6,3,1,2,'t');
    for(const x of[-1,1])f.box(x,17,3,1,2,1,'m').set(x,16,5,'k');
    [[1,8,-2],[1,7,1],[-1,7,-1],[0,9,3],[1,11,3],[0,13,4],[1,10,4],[-1,12,4],[1,6,-1],[1,14,3],[-1,9,4],[0,8,-1]].forEach(a=>f.set(...a,'m'));
    f.box(0,5,-4,1,3,1,'m');
  },
  Windmill(f){
    f.disc(0,-1,3.3,0,3,'w').disc(0,-1,2.8,3,4,'w').disc(0,-1,2.3,7,3,'w').box(0,0,2,1,3,1,'b').box(0,5,2,1,2,1,'L');
    f.disc(0,-1,2.6,10,1,'n').disc(0,-1,2,11,1,'n').disc(0,-1,1,12,1,'n').box(0,9,2,1,1,3,'k');
    for(let i=1;i<7;i++){f.set(i,9,4,'m').set(-i,9,4,'m').set(0,9+i,4,'m').set(0,9-i,4,'m');
      if(i>1)f.set(i,10,4,'r').set(-i,8,4,'r').set(-1,9+i,4,'r').set(1,9-i,4,'r')}
    f.set(0,9,5,'y');
  },
  Dinosaur(f){
    for(const s of[-1,1])f.box(s*2,0,0,2,4,3,'v').box(s*2,0,2,2,1,2,'v').box(s*3,7,3,1,1,2,'v');
    f.ball(0,6,-1,2.6,3.2,3.4,'v').box(0,4,2,3,4,1,'p').box(0,9,1,3,3,3,'v');
    f.box(0,11,3,5,2,6,'v').box(0,13,2,5,1,3,'v').box(0,10,4,3,1,4,'v');
    for(const x of[-2,0,2])f.set(x,11,6,'w');
    for(const s of[-1,1])f.set(s*2,13,4,'w').set(s*2,12,5,'k');
    for(let i=0;i<5;i++)f.box(0,Math.max(1,5-i),-4-i,i<2?3:i<4?2:1,i<3?2:1,1,'v');
    [[14,1],[12,-1],[10,-2],[8,-5]].forEach(([y,z])=>f.set(0,y,z,'y'));
  },
  Duck(f){
    f.box(0,0,-1,7,3,9,'y').box(0,3,-1,5,1,7,'y').box(0,3,-5,3,2,3,'y').box(0,5,-6,1,1,1,'y');
    for(const x of[-4,4])f.box(x,1,-1,1,2,5,'o').box(x,1,-4,1,1,1,'o');
    f.box(0,4,2,5,4,5,'y').box(0,8,2,3,1,3,'y').box(0,5,5,3,1,3,'o').box(0,6,5,3,1,1,'o');
    for(const x of[-2,2])f.box(x,6,4,1,2,1,'k').set(x,7,4,'w');
  },
  Whale(f){
    f.box(0,0,0,7,4,10,'b').box(0,4,-1,5,1,7,'b').box(0,0,1,7,1,8,'w').box(0,1,5,5,1,1,'w');
    f.set(-3,2,4,'k').set(3,2,4,'k').box(-4,1,0,1,1,3,'n').box(4,1,0,1,1,3,'n').box(-5,0,-1,1,1,2,'n').box(5,0,-1,1,1,2,'n');
    f.box(0,2,-6,3,2,2,'b').box(0,4,-7,3,1,2,'n').box(-3,5,-7,3,1,2,'n').box(3,5,-7,3,1,2,'n');
    f.box(0,5,1,1,4,1,'s').box(0,9,1,5,1,1,'s').set(-2,8,1,'w').set(2,8,1,'w').box(0,9,1,1,1,3,'w');
  }
};
/* Where each build stands, and the figures it cycles through. Add names here. */
export const SITES = [
  {at:[0,0],   figures:['Castle','Dragon'],       size:[16,17]},
  {at:[-17,-13],figures:['Rocket','Robot'],       size:[9,20]},
  {at:[17,-12],figures:['Apple tree','Giraffe'],  size:[9,18]},
  {at:[-21,6], figures:['Windmill','Dinosaur'],   size:[9,16]},
  {at:[21,6],  figures:['House','Elephant'],      size:[10,12]},
  {at:[-13,25],figures:['Lighthouse','Ship'],     size:[10,18],water:true},
  {at:[12,26], figures:['Duck','Whale'],          size:[9,11],water:true}
];
export const TRACK = 13.5, LAND = 26.5, SEA = 34;
