/* Moving photographs behind the top of the dashboard: 21 views, three a day. */
(()=>{
/* 21 views: Monday morning, afternoon, evening, then Tuesday... */
const VIEWS=[
 {id:'bridge',by:'Shai Pal',name:'Mist over Lake Kawaguchi',kanji:'朝霧',base:'#111a2c',on:'#35506f',bar:'#ffd0a0',at:[.51,.66],z:1.24,ay:.9,scrim:.8,
  sky:[[.62,.36],[1,.28],[1,.60],[.63,.59],[.60,.50]],skyV:[.034,.004],blur:.8,mist:[[0,.565],[1,.565],[1,.612],[0,.60]],mistV:[.030,0],water:[[0,.675],[.61,.685],[.54,.70],[.35,.755],[0,.85]],water2:[[1,.72],[1,1],[.30,1],[.30,.89],[.52,.80],[.53,.84],[.59,.84],[.60,.74],[.66,.735],[.7,.72]],hor:.66,amp:.6,tw:[.62,.72,.9],haze:[.46,.80,.55],hazeC:'#aab0c8'},
 {id:'ashi',by:'Evgeni Gitlits',name:'Fuji above Lake Ashi',kanji:'富士',base:'#0e2233',on:'#28566f',bar:'#ffd98a',at:[.39,.60],z:1.14,ay:.75,scrim:.9,
  sky:[[0,.37],[.22,.31],[.27,.37],[.26,.46],[.36,.45],[.5,.42],[.55,.35],[.66,.31],[.71,.38],[.6,.42],[.45,.48],[.36,.56],[.30,.58],[.2,.50],[0,.48]],skyV:[.024,-.004],blur:.45,mist:[[.78,.05],[1,.03],[1,.26],[.78,.26]],mistV:[.030,0],water:[[0,.845],[1,.848],[1,1],[0,1]],hor:.838,amp:.9,glint:.6,sway:[[.03,.76],[.2,.68],[.4,.56],[.6,.46],[1,.32],[1,.82],[.8,.84],[.8,.70],[.68,.70],[.68,.83],[.05,.83]]},
 {id:'cap',by:'Vien Dinh',name:'Fuji under a cloud cap',kanji:'雲',base:'#0a1220',on:'#27456e',bar:'#ff9f7a',at:[.453,.63],z:1.32,ay:.12,
  sky:[[.30,.225],[.60,.225],[.60,.335],[.52,.30],[.45,.27],[.40,.30],[.30,.33]],skyV:[.012,0],blur:.35,water:[[.25,.565],[.53,.548],[.57,.585],[1,.605],[1,1],[0,1],[0,.82],[.18,.70],[.25,.67]],hor:.545,amp:1,sway:[[0,.14],[.14,.24],[.27,.32],[.30,.45],[.24,.56],[0,.58]],sway2:[[.56,.45],[.6,.34],[.75,.28],[.87,.24],[1,.27],[1,.56],[.56,.55]],haze:[.47,.60,.30],hazeC:'#8c93b8'},
 {id:'haze',by:'Manos Konstantinidis',name:'Miyajima gate in the haze',kanji:'鳥居',base:'#122a3c',on:'#2f6178',bar:'#ffa877',at:[.505,.72],z:1.34,ay:.62,scrim:.95,
  water:[[0,.60],[.35,.578],[1,.568],[1,1],[0,1]],hor:.565,amp:.9,glint:.45,haze:[.38,.62,.62],hazeC:'#dfe6ff',sway:[[0,.50],[.2,.50],[.37,.54],[.3,.58],[0,.59]]},
 {id:'gate',by:'JD-Photos',name:'Miyajima gate at high tide',kanji:'宮島',base:'#0f2232',on:'#2a5670',bar:'#ff9a66',at:[.685,.74],z:1,ay:.5,scrim:.85,
  water:[[0,.585],[1,.588],[1,1],[0,1]],hor:.578,amp:1,glint:.55,haze:[.30,.60,.30],hazeC:'#c2d4ec'},
 {id:'torii',by:'WANG Tianfang',name:'Sunset at the Miyajima gate',kanji:'鳥居',base:'#14100d',on:'#5a4326',bar:'#ffc86e',at:[.655,.77],z:1.14,
  water:[[0,.66],[.4,.66],[.52,.645],[1,.632],[1,1],[0,1]],hor:.63,amp:.85,glint:1.05,sun:[.474,.358,.9],scrim:0.82,keep:1},
 {id:'bamboo',by:'Atsushi Tsubokura',name:'Bamboo grove in Arashiyama',kanji:'竹林',base:'#0f170b',on:'#41602a',bar:'#cfe88a',at:[.51,.66],z:1.26,ay:.45,scrim:.75,
  culm:1,rays:[.52,.0,2],raysC:'#e6ffb8'},
 {id:'kinkaku',by:'Fynn Geerdsen',name:'Golden Pavilion, Kyoto',kanji:'金閣',base:'#10191d',on:'#46552a',bar:'#ffd566',at:[.665,.74],z:1.06,ay:.5,scrim:.9,lift:1.25,
  sky:[[0,0],[1,0],[1,.30],[.72,.33],[.66,.30],[.60,.34],[.5,.36],[.2,.38],[0,.34]],skyV:[.040,-.003],water:[[.42,.69],[1,.70],[1,1],[0,1],[0,.86],[.12,.845],[.42,.845]],water2:[[0,.72],[.28,.70],[.28,.735],[.12,.765],[.1,.8],[0,.8]],hor:.69,amp:.8,sway:[[0,.42],[.48,.42],[.48,.64],[.35,.72],[.18,.72],[0,.68]],sway2:[[.86,.42],[1,.34],[1,.68],[.86,.66]]},
 {id:'kyoto',by:'Varun Goregaonkar',name:'Sun rays over Kyoto',kanji:'京都',base:'#0c1214',on:'#4a3b42',bar:'#f2b3a4',at:[.615,.70],z:1.06,ay:.4,
  sky:[[0,0],[1,0],[1,.66],[.90,.67],[.77,.69],[.755,.56],[.75,.48],[.64,.42],[.628,.40],[.625,.19],[.604,.19],[.60,.40],[.59,.42],[.48,.49],[.475,.57],[.47,.67],[.43,.73],[0,.71]],skyV:[.030,-.003],rays:[.70,.14,1],lift:1.32,scrim:0.95},
 {id:'dawn',by:'Wren Chai',name:'Mount Fuji at dawn',kanji:'富士',base:'#121634',on:'#4a3560',bar:'#ff9d84',at:[.775,.77],z:1,
  sky:[[0,0],[1,0],[1,.52],[.92,.44],[.80,.33],[.75,.33],[.62,.50],[.52,.60],[0,.62]],skyV:[.085,0],blur:1.7,mist:[[0,.66],[.35,.66],[.55,.61],[1,.57],[1,.80],[0,.80]],mistV:[.060,.004],water:[[0,.86],[1,.86],[1,1],[0,1]],hor:.856,amp:.5,tw:[.76,.86,.9],haze:[.53,.84,.42],hazeC:'#d79aa8'},
 {id:'chureito',by:'David Edelstein',name:'Chureito Pagoda and Fuji',kanji:'五重塔',base:'#0f2030',on:'#7a3028',bar:'#ff9d80',at:[.80,.76],z:1.04,ay:.1,scrim:.9,
  sky:[[.42,0],[.77,0],[.775,.30],[.75,.35],[.66,.40],[.60,.44],[.52,.38],[.46,.32],[.38,.30],[.36,.20],[.41,.12]],skyV:[.030,0],blur:.8,mist:[[.27,.44],[.42,.42],[.62,.46],[.60,.54],[.20,.54]],mistV:[.026,0],sway:[[0,0],[.38,.08],[.33,.30],[.28,.45],[.15,.54],[0,.54]],sway2:[[0,.56],[.15,.58],[.5,.72],[.60,.80],[.60,1],[0,1]],swayBy:1.6},
 {id:'dusk',by:'Takashi Miyazaki',name:'Fuji at twilight',kanji:'夕暮',base:'#0c1038',on:'#363c94',bar:'#ffc9b0',at:[.685,.74],z:1.02,ay:.5,scrim:.7,
  water:[[0,.555],[.7,.555],[.78,.62],[.82,.72],[1,.80],[1,1],[0,1]],hor:.54,amp:.6,haze:[.45,.66,.66],hazeC:'#c3b8ee',sway:[[.73,.56],[.85,.53],[1,.52],[1,.76],[.82,.70]]},
 {id:'skytree',by:'Ramses Cabello',name:'Tokyo Skytree at sunrise',kanji:'東京',base:'#2a2338',on:'#6a5270',bar:'#ffb9a0',at:[.572,.72],z:1,ay:.5,scrim:1.05,
  sky:[[0,0],[1,0],[1,.72],[.84,.72],[.76,.70],[.64,.80],[.61,.66],[.60,.15],[.545,.15],[.53,.66],[.48,.72],[.4,.78],[0,.80]],skyV:[.100,-.008],blur:1.7,haze:[.50,1,.75],hazeC:'#ffd6c6'},
 {id:'rainbow',by:'Cem Ersozlu',name:'Summer clouds over Tokyo Bay',kanji:'夏空',base:'#0a1a36',on:'#1f4f8c',bar:'#ffd98a',at:[.66,.70],z:1.02,ay:.5,scrim:1,
  sky:[[0,0],[1,0],[1,.54],[.55,.53],[.42,.50],[.40,.46],[.34,.46],[.25,.52],[0,.53]],skyV:[.036,-.008],water:[[0,.735],[.3,.728],[.34,.69],[.46,.70],[.56,.735],[.96,.725],[1,.72],[1,.90],[.6,.86],[.42,.84],[.36,.84],[.22,.86],[0,.86]],hor:.68,amp:.6,glint:.8,sway:[[.08,.99],[.12,.86],[.28,.86],[.28,.99]]},
 {id:'tokyo',by:'Marek Okon',name:'Tokyo Tower in the blue haze',kanji:'東京',base:'#041626',on:'#174766',bar:'#ff9450',at:[.706,.74],z:1.02,
  tw:[.44,1,1.1],haze:[.34,.86,.34],hazeC:'#4d86a4',beacon:1,road:1,warm:1},
 {id:'castle',by:'Rafael Hoyos Weht',name:'Osaka Castle above the moat',kanji:'大阪',base:'#17201f',on:'#5c4a20',bar:'#ffcf6a',at:[.74,.77],z:1.04,ay:.1,scrim:1,
  sky:[[0,0],[.74,0],[.76,.09],[.72,.11],[.66,.13],[.62,.24],[.60,.35],[.5,.41],[.4,.29],[.38,.29],[.37,.45],[.3,.47],[0,.46]],skyV:[.040,-.003],water:[[.06,.64],[.23,.61],[.22,.69],[.30,.83],[.46,.80],[.64,.97],[.62,1],[.15,1],[.17,.85],[.17,.75]],hor:.60,amp:.55,sway:[[.74,0],[1,0],[1,.55],[.83,.55],[.88,.36],[.80,.25]],sway2:[[0,.62],[.17,.74],[.18,.86],[.14,1],[0,1]],swayBy:1.7},
 {id:'moat',by:'Nizar F',name:'Clouds over the castle moat',kanji:'大阪城',base:'#13202a',on:'#4d5a3e',bar:'#ffd9a0',at:[.62,.60],z:1.02,ay:.4,scrim:.9,lift:1.4,
  sky:[[.46,0],[1,0],[1,.42],[.88,.54],[.6,.58],[.45,.52],[.27,.50],[.22,.41],[.10,.42],[0,.42],[0,.08],[.2,.06],[.24,.24],[.43,.25]],skyV:[.040,-.004],water:[[.57,.70],[.74,.70],[.77,.85],[.84,1],[0,1],[0,.82],[.24,.79]],hor:.69,amp:.8,glint:.5,sway:[[.18,0],[.46,0],[.44,.24],[.26,.23]],sway2:[[.84,.6],[.92,.52],[1,.45],[1,.7],[.84,.7]],swayBy:1.8},
 {id:'osaka',by:'Shai Pal',name:'Osaka Castle at blue hour',kanji:'大阪',base:'#0b1a2e',on:'#25507e',bar:'#ffd27a',at:[.51,.66],z:1.24,ay:.86,
  sky:[[0,0],[1,0],[1,.79],[.88,.79],[.71,.80],[.68,.72],[.63,.60],[.605,.52],[.54,.45],[.498,.415],[.43,.50],[.36,.63],[.32,.76],[.27,.71],[.1,.685],[0,.75]],skyV:[.034,-.006],sway:[[0,.72],[.1,.69],[.26,.70],[.33,.80],[.32,.92],[0,1]],sway2:[[.60,.92],[.72,.80],[.86,.80],[.96,.84],[1,.90],[1,1],[.6,1]],tw:[.40,.84,.25],warm:1,scrim:1},
 {id:'clouds',by:'Jason Leung',name:'Fuji above a sea of clouds',kanji:'雲海',base:'#20193a',on:'#5a4a86',bar:'#ffb59c',at:[.50,.66],z:1.24,ay:.75,scrim:.85,
  mist:[[0,.49],[.35,.515],[.46,.535],[.58,.535],[1,.55],[1,1],[0,1]],mistV:[.036,.006],haze:[.44,1,.42],hazeC:'#ffc2b6'},
 {id:'waves',by:'Juliana Barquero',name:'Waves below Mount Fuji',kanji:'波',base:'#07141c',on:'#2a4c5c',bar:'#ffcf9a',at:[.50,.70],z:1.2,ay:0,scrim:.75,lift:1.25,
  water:[[.45,.52],[1,.512],[1,1],[.72,1],[.45,.86],[.30,.76],[.1,.62],[.17,.60],[.38,.61],[.48,.60]],hor:.500,amp:1.5,glint:1.1,haze:[.22,.52,.34],hazeC:'#d8b89a'},
 {id:'stars',by:'Takashi Miyazaki',name:'Fuji under the stars',kanji:'星空',base:'#07061c',on:'#332f7c',bar:'#b9b4ff',at:[.51,.70],z:1.16,ay:.75,
  water:[[0,.658],[.5,.658],[.59,.69],[.66,.76],[.72,.86],[.8,.95],[.84,1],[0,1]],hor:.652,amp:.9,sway:[[.62,.70],[.70,.61],[1,.56],[1,.74],[.66,.73]],tw:[.59,.665,1.2],stars:.46,meteors:1,haze:[.50,.66,.22],hazeC:'#7a70c8'}
];
const BLOB={'bridge':'b50aa3fa99ff6fa71acadd95e1b453bf','ashi':'ccc867543e0b3ef181cf5fa131709e4e','cap':'a47518f963e1993a5e6e3ad766afef86','haze':'4226926dc341bfa1b8483743fecd5cf6','gate':'abafa2dc8c98535c79d51e0c8191f3f2','torii':'ad161dc0d1cd233c7e5b5ed48a6f5be7','bamboo':'b91cd1df2c5036a69e8ccb2dbd167fcb','kinkaku':'32409b29f43addd8e651029a9fbe84f7','kyoto':'2bfe1126d6049b7cb0568e5504b91498','dawn':'a92e65ce5c64e0d1be3243d95931f6fa','chureito':'1c4d9c6ae18228d82ce176a77be3bd39','dusk':'d8ae54231eec5ac1822be5f644673e3f','skytree':'52fa71abae39ee218e3b037d704ed6c6','rainbow':'562cb38a19a265fad6299a87fba5d00d','tokyo':'7beb245205e6f9a6cad9a041ef692a6b','castle':'11e2f12b36b03bdebd1f708c1e866532','moat':'dce9d868965c412a60bd6ee89715424f','osaka':'e36dac8decee59d89d0da2a97efff4c4','clouds':'788873a5988d530e6267f0cd2bd31ac0','waves':'00110480142125a83f3decb1793fca64','stars':'b0c5c91c019afcede8d67f544e643bbc'};
const PHOTO=v=>'/_blob/'+BLOB[v.id];
const VSH=`#version 300 es
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}`;
const FSH=`#version 300 es
precision highp float;
uniform sampler2D uImg,uM1,uM2;uniform vec2 uOut,uImgPx,uOff,uScl,uSkyV,uMistV,uMouse;uniform float uT,uHor,uAmp,uGlint,uStars,uMeteors,uBeacon,uRoad,uWarm,uNarrow,uLift,uScrim,uKeep,uSway,uCulm,uEnd,uPx;uniform vec3 uRaysC,uTw,uHaze,uHazeC,uBase,uSun,uRays;
out vec4 o;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n2(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.7;a*=.5;}return s;}
vec3 T(vec2 u){return texture(uImg,u).rgb;}
float L(vec3 c){return dot(c,vec3(.299,.587,.114));}
vec3 flow(vec2 u,vec2 v,float per){ // two overlapping passes of the same drift, so it never jumps
  float a=fract(uT/per),b=fract(a+.5);vec2 w=vec2(n2(u*vec2(5.,9.)+uT*.03)-.5,n2(u*vec2(6.,11.)+7.-uT*.025)-.5)*.35*length(v);
  return mix(T(u-v*(a-.5)-w),T(u-v*(b-.5)-w),abs(a*2.-1.));}
void main(){
  vec2 f=vec2(gl_FragCoord.x,uOut.y-gl_FragCoord.y)/uOut;vec2 u=uOff+f*uScl;
  vec4 m=texture(uM1,u),k=texture(uM2,u);float asp=uImgPx.x/uImgPx.y;
  u+=uMouse*(.0035+.0065*smoothstep(.35,1.,u.y)-.004*m.g);
  vec3 c;vec2 q=u;float g=0.;
  if(k.r>.01){ // trees lean and spring back on the spot; the gust passes over them, the shape does not travel
    float ph=n2(u*vec2(5.,2.5)+3.)*9.,gu=.45+.95*n2(vec2(uT*.22-u.x*2.,5.)),lf=n2(u*vec2(60.,60./asp))*20.;
    q+=uSway*k.r*(vec2(.0017*gu*(sin(uT*1.15-ph)+.35*sin(uT*2.3-ph*1.9)),0.)+.00035*gu*vec2(sin(uT*3.1+lf),cos(uT*2.7+lf)));}
  float leaf=0.;
  if(uCulm>.5){ // bamboo: each stem is fixed at its foot and leans as one piece, furthest at the top
    float d=.505-u.x,root=.88-.92*abs(d),h=max(root-u.y,0.)/.88;
    float x0=u.x-.11*h*clamp(d*6.,-1.,1.)*(1.-1.5*abs(d)); // the stem's foot, so its whole length shares one moment
    float ph=n2(vec2(x0*4.,2.))*3.2+x0*2.,gu=n2(vec2(uT*.17-x0*1.1,7.));
    float w=(.30+1.1*gu)*(.40+.60*sin(uT*1.02-ph))+.16*gu*sin(uT*2.05-ph*1.6);
    q.x-=.0165*pow(h,1.6)*w;q.y-=.0022*h*h*w*w;
    float gr=exp(-pow((u.y-root-.035)/.075,2.))*smoothstep(.05,.13,abs(d));
    q.x-=gr*.0030*(.4+gu)*sin(uT*1.5-u.x*13.+n2(u*vec2(9.,5.))*2.5);
    leaf=smoothstep(.26,.50,textureLod(uImg,q,5.).g)*smoothstep(0.,.12,h);float lf=n2(u*vec2(70.,70./asp))*20.;
    q+=leaf*.00045*(.4+gu)*vec2(sin(uT*3.3+lf),cos(uT*2.9+lf));
    leaf*=n2(vec2(u.x*7.-uT*.45,u.y*6.+uT*.12))-.5;}
  if(m.r>.01){
    float d=max(u.y-uHor,0.),z=1./(d+.035);vec2 w=vec2((u.x-.5)*z*asp,z*2.1);
    float a=n2(w*vec2(1.5,3.)+vec2(uT*.12,-uT*.62))-.5,b=n2(w*vec2(4.,8.)+vec2(-uT*.25,-uT*1.05))-.5,e=n2(w*vec2(10.,18.)+vec2(uT*.4,-uT*1.7))-.5;
    q+=m.r*uAmp*vec2((a*.5+b*.35+e*.22)*(.0015+d*.034),(a*.6+b*.5+e*.3)*(.0012+d*.062));g=(b*.55+e*.75+a*.25)*m.r;
  }
  c=T(q);
  if(m.g>.01)c=mix(c,flow(u,uSkyV*m.g,30.),smoothstep(0.,.12,m.g));
  if(m.b>.01)c=mix(c,flow(u,uMistV*m.b,22.),smoothstep(0.,.12,m.b));
  c*=1.+.34*leaf;
  c=1.-pow(max(1.-c,0.),vec3(uLift));float l=L(c);
  if(uGlint>0.)c*=1.+uGlint*g*2.1*smoothstep(.12,.55,l)*smoothstep(1.02,.80,l)+uGlint*max(g,0.)*.5*m.r;
  if(uTw.z>0.){ // small lights flicker; walls and streets do not
    float in_=smoothstep(uTw.x-.02,uTw.x+.02,u.y)*smoothstep(uTw.y+.02,uTw.y-.02,u.y);vec3 bl=textureLod(uImg,q,4.).rgb;float hi=smoothstep(.05,.30,l-L(bl));
    vec2 cell=floor(u*uImgPx/9.);float r=h21(cell),fl=sin(uT*(1.3+4.*r)+r*60.);
    c*=1.+in_*uTw.z*hi*(.30*fl+.10);
    float red=smoothstep(.12,.3,c.r-max(c.g,c.b));
    if(uBeacon>.5)c*=1.-.85*red*smoothstep(.55,.5,u.y)*step(u.x,.62)*smoothstep(-.1,.6,sin(uT*1.9+floor(u.x*24.)*1.7));
    if(uRoad>.5)c*=1.+hi*.9*(n2(vec2(u.x*40.+u.y*90.-uT*2.2,u.x*70.))-.45)*smoothstep(.72,.78,u.y)*step(u.x,.62);
  }
  if(uWarm>.5){vec3 b5=textureLod(uImg,u,5.5).rgb;float w=max(b5.r-b5.b,0.);c+=b5*w*(.55+.22*sin(uT*.7)+.12*sin(uT*1.9));}
  if(uStars>0.){float in_=smoothstep(uStars,uStars-.12,u.y);vec3 bl=textureLod(uImg,u,3.5).rgb;vec3 st=max(c-bl,0.);float r=h21(floor(u*uImgPx/14.));c+=st*in_*(1.1+1.7*sin(uT*(.9+3.2*r)+r*50.));}
  if(uMeteors>.5)for(int i=0;i<3;i++){float fi=float(i),P=6.5+fi*2.9,tt=uT+fi*3.1,cy=floor(tt/P),x=(tt-cy*P)/.95;if(x<1.){vec2 r=h22(vec2(cy+2.,fi*9.+1.));vec2 st=vec2(.35+.6*r.x,.04+.16*r.y),dir=normalize(vec2(-.82,.36+.25*r.y));
    vec2 v=(u-st)*vec2(1.,1./asp)-dir*x*.30;float al=dot(v,-dir),ac=dot(v,vec2(-dir.y,dir.x));c+=vec3(.86,.93,1.)*exp(-ac*ac/(4e-7+al*2e-6*step(0.,al)))*smoothstep(.15,0.,al)*smoothstep(-.001,.001,al)*sin(3.14159*x)*1.15;}}
  if(uSun.z>0.){float r=length((u-uSun.xy)*vec2(1.,1./asp));c+=vec3(1.,.66,.28)*uSun.z*(exp(-r*7.)*(.10+.05*sin(uT*.6))+exp(-r*2.6)*.05*sin(uT*.37));}
  if(uRays.z>0.){vec2 v=(u-uRays.xy)*vec2(1.,1./asp);float a=atan(v.x,v.y),r=length(v);float s=fbm(vec2(a*7.+uT*.05,uT*.07))*.6+fbm(vec2(a*17.-uT*.08,uT*.05+4.))*.4;
    float beam=smoothstep(.44,.72,s)*smoothstep(.03,.14,r)*exp(-r*2.3)*smoothstep(-.02,.10,v.y);c+=uRaysC*beam*.34*(uRays.z>1.5?.8:smoothstep(0.,.3,m.g));c*=1.+.10*sin(uT*.45)*exp(-r*5.);}
  if(uHaze.z>0.){float b=smoothstep(uHaze.x,mix(uHaze.x,uHaze.y,.45),u.y)*smoothstep(uHaze.y,mix(uHaze.x,uHaze.y,.6),u.y);float h=fbm(vec2(u.x*3.2-uT*.060,u.y*9.+uT*.020)+fbm(vec2(u.x*2.+uT*.035,u.y*5.))*1.2);
    float a=b*uHaze.z*smoothstep(.34,.78,h)*1.6;c=1.-(1.-c)*(1.-uHazeC*a*.75);}
  vec2 px=f*vec2(uOut.x/uPx,uOut.y/uPx); // css pixels
  vec2 s=uNarrow>.5?(px-vec2(150.,215.))/vec2(320.,240.):(px-vec2(uOut.x/uPx*.5-330.,225.))/vec2(720.,320.);
  float sc=exp(-dot(s,s)*1.15)*(1.-uKeep*.92*smoothstep(.72,.97,L(c)));c=mix(c,c*(.26+.42*uBase/max(max(uBase.r,uBase.g),max(uBase.b,.01))),min(sc*uScrim,1.));c*=mix(.78,1.,smoothstep(0.,110.,px.y));
  float ed=smoothstep(uEnd-300.,uEnd-6.,px.y);c=mix(c,uBase,ed*ed*(3.-2.*ed));
  c+=(h21(gl_FragCoord.xy+fract(uT)*50.)-.5)*.010;o=vec4(c,1);
}`;
class LivePhoto{
  constructor(cv,url){this.cv=cv;this.url=url;const gl=this.gl=cv.getContext('webgl2',{antialias:false,alpha:false,preserveDrawingBuffer:true});if(!gl)throw new Error('WebGL2 not available');
    const p=this.p=gl.createProgram();[[gl.VERTEX_SHADER,VSH],[gl.FRAGMENT_SHADER,FSH]].forEach(([t,s])=>{const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)});gl.linkProgram(p);gl.useProgram(p);
    this.u={};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const a=gl.getActiveUniform(p,i);this.u[a.name]=[gl.getUniformLocation(p,a.name),a.type]}
    gl.bindVertexArray(gl.createVertexArray());this.store={}}
  set(o){const gl=this.gl;for(const k in o){const e=this.u[k];if(!e)continue;const v=o[k];e[1]===gl.FLOAT?gl.uniform1f(e[0],v):e[1]===gl.FLOAT_VEC2?gl.uniform2f(e[0],...v):e[1]===gl.FLOAT_VEC3?gl.uniform3f(e[0],...v):gl.uniform1i(e[0],v)}}
  tex(src,mip,w,h){const gl=this.gl,t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);w?gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,src):gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);
    if(mip)gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,mip?gl.LINEAR_MIPMAP_LINEAR:gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.MIRRORED_REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);return t}
  mask(polys,pad){ // up to 4 outlines -> one soft RGBA mask. "pad" pulls the edge in, so what moves never drags its neighbour along
    const W=384,H=256,out=new Uint8Array(W*H*4),c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d',{willReadFrequently:true});
    polys.forEach((ps,ch)=>{x.globalCompositeOperation='source-over';x.fillStyle='#000';x.fillRect(0,0,W,H);const R=pad[ch];(ps||[]).filter(Boolean).forEach(q=>{const pa=new Path2D();q.forEach(([a,b],i)=>{const X=a<=0?-60:a>=1?W+60:a*W,Y=b<=0?-60:b>=1?H+60:b*H;i?pa.lineTo(X,Y):pa.moveTo(X,Y)});pa.closePath();x.fillStyle='#fff';x.fill(pa);if(R>=1){x.strokeStyle='#000';x.lineWidth=R*2.2;x.lineJoin='round';x.stroke(pa)}});
      const d=x.getImageData(0,0,W,H).data;let a=new Float32Array(W*H);for(let i=0;i<W*H;i++)a[i]=d[i*4];const r=R<1?0:Math.max(1,Math.round(R*.55));
      for(let n=0;n<3;n++)for(const[len,cnt,st,sk]of[[W,H,1,W],[H,W,W,1]]){const b=new Float32Array(W*H);for(let j=0;j<cnt;j++){let s=0;const at=i=>a[j*sk+Math.min(len-1,Math.max(0,i))*st];for(let i=-r;i<=r;i++)s+=at(i);for(let i=0;i<len;i++){b[j*sk+i*st]=s/(2*r+1);s+=at(i+r+1)-at(i-r)}}a=b}
      for(let i=0;i<W*H;i++)out[i*4+ch]=a[i]});
    return this.tex(out,false,W,H)}
  load(v){return this.store[v.id]||(this.store[v.id]=new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok({img:this.tex(i,true),w:i.naturalWidth,h:i.naturalHeight,m1:this.mask([v.water&&[v.water,v.water2],v.sky&&[v.sky],v.mist&&[v.mist]],[1,11*(v.blur||1),7]),m2:this.mask([[v.sway,v.sway2]],[5])});i.onerror=()=>no(new Error('photo '+v.id));fetch(this.url(v)).then(r=>{if(!r.ok)throw new Error('photo '+r.status);return r.blob()}).then(b=>i.src=URL.createObjectURL(b)).catch(no)}))}
  size(w,h,dpr){const s=Math.min(dpr,Math.sqrt(3.2e6/(w*h)));this.px=s;this.w=w;this.h=h;const W=Math.round(w*s),H=Math.round(h*s);if(this.cv.width!==W||this.cv.height!==H){this.cv.width=W;this.cv.height=H}}
  draw(v,a,t,mouse){const gl=this.gl,{w,h}=this,nar=w<700,ia=a.w/a.h;const z=(nar?1.02:v.z)*(1.03+.018*Math.sin(t*.055-1.2));
    const cover=h;let sw=w,sh=w/ia;if(sh<cover){sh=cover;sw=cover*ia}sw*=z;sh*=z;const cx=Math.min(sw-w,Math.max(0,v.at[0]*sw-(nar?.5:v.at[1])*w+Math.sin(t*.043)*6)),cy=Math.max(0,sh-Math.max(cover,Math.min(h,sh)))*(v.ay===undefined?.5:v.ay)+Math.max(0,Math.min(h,sh)-cover)*(v.ay===undefined?.5:v.ay)*(sh<h?1:0);
    const X=s=>[1,3,5].map(i=>parseInt(s.slice(i,i+2),16)/255);gl.viewport(0,0,this.cv.width,this.cv.height);[a.img,a.m1,a.m2].forEach((x,i)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,x)});
    this.set({uImg:0,uM1:1,uM2:2,uOut:[this.cv.width,this.cv.height],uImgPx:[a.w,a.h],uOff:[cx/sw,cy/sh],uScl:[w/sw,h/sh],uT:t,uPx:this.px,uEnd:1e6,uNarrow:nar?1:0,uMouse:mouse||[0,0],uSkyV:v.skyV||[0,0],uMistV:v.mistV||[0,0],uHor:v.hor||1,uAmp:v.amp||0,uGlint:v.glint||0,uLift:v.lift||1,uScrim:(v.scrim||.82)*(this.fade===undefined?1:this.fade),uKeep:v.keep||0,uSway:v.swayBy||1,uCulm:v.culm||0,uRaysC:X(v.raysC||'#ffccb8'),uStars:v.stars||0,uMeteors:v.meteors||0,uBeacon:v.beacon||0,uRoad:v.road||0,uWarm:v.warm||0,uTw:v.tw||[0,0,0],uHaze:v.haze||[0,0,0],uHazeC:X(v.hazeC||'#000000'),uSun:v.sun||[0,0,0],uRays:v.rays||[0,0,0],uBase:X(v.base)});gl.drawArrays(gl.TRIANGLES,0,3)}
}

const PARTS=['Morning','Afternoon','Evening'],DAYS=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],LONG=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
/* Morning 05:00-11:59, afternoon 12:00-16:59, evening 17:00-04:59, UK time. The small hours belong to the evening before. */
const london=()=>{const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{weekday:'short',hour:'2-digit',hourCycle:'h23',timeZone:'Europe/London'}).formatToParts(new Date()).map(x=>[x.type,x.value]));const h=+p.hour,d=DAYS.indexOf(p.weekday);return h<5?((d+6)%7)*3+2:d*3+(h<12?0:h<17?1:2)};
const seal=document.getElementById('bg-seal'),live=document.getElementById('bg-live'),old=document.getElementById('bg-old'),root=document.getElementById('top');
let today=london(),cur=-1,view=null,art=null,scene=null,last=0,mouse=[0,0],aim=[0,0];
const still=matchMedia('(prefers-reduced-motion: reduce)'),t0=performance.now(),clock=()=>8+(performance.now()-t0)/1000;
function fit(){const b=live.parentNode.getBoundingClientRect();if(scene)scene.size(b.width,b.height,devicePixelRatio||1)}
async function show(i){
  if(i===cur)return;cur=i;const v=VIEWS[i];let a=null;
  // the photo first, then the change: a slow or failed download never leaves a gap, and is tried again
  if(scene)for(let n=0;!a;n++){try{a=await scene.load(v)}catch(e){delete scene.store[v.id];await new Promise((r)=>setTimeout(r,Math.min(60000,2000*2**n)))}if(cur!==i)return}
  seal.textContent=v.kanji;root.style.setProperty('--base',v.base);root.style.setProperty('--on',v.on);document.body.style.background=v.base;
  if(!scene){live.parentNode.style.background=`linear-gradient(transparent 70%,${v.base}),url("${PHOTO(v)}") ${v.at[0]*100}% 50%/cover`;live.style.display='none';return}
  if(view&&!still.matches){old.width=live.width;old.height=live.height;old.getContext('2d').drawImage(live,0,0);old.style.transition='none';old.style.opacity=1;old.offsetWidth;old.style.transition='opacity 2.4s';old.style.opacity=0}
  view=v;art=a;fit();scene.draw(v,a,still.matches?8:clock(),mouse);
}
// if a box around the page stops "sticky" working, move the photo by the difference
let dy=0;
function pin(){const p=live.parentNode,b=p.getBoundingClientRect().bottom-dy,r=root.getBoundingClientRect(),d=Math.max(0,Math.round(Math.min(innerHeight,r.bottom)-b));if(d!==dy){dy=d;p.style.transform=d?`translateY(${d}px)`:''}return r.top}
function tick(n){requestAnimationFrame(tick);const top=pin();if(!view||still.matches||n-last<30)return;last=n;scene.fade=Math.min(1,Math.max(0,1+top/350));mouse=mouse.map((m,k)=>m+(aim[k]-m)*.05);scene.draw(view,art,clock(),mouse)}
try{scene=new LivePhoto(live,PHOTO)}catch(e){console.warn(e.message)}
if(scene){fit();addEventListener('resize',()=>{fit();if(view)scene.draw(view,art,still.matches?8:clock(),mouse)});addEventListener('pointermove',(e)=>{if(e.pointerType==='mouse')aim=[e.clientX/innerWidth*2-1,e.clientY/innerHeight*2-1]})}
requestAnimationFrame(tick);
// the frame leaves a gap under the page: let the page, and so the photo, reach into it
let gap=0;for(let e=root.parentElement;e;e=e.parentElement){const c=getComputedStyle(e);gap+=(parseFloat(c.paddingBottom)||0)+(e===document.body?0:parseFloat(c.marginBottom)||0)}
gap=Math.min(gap,160);root.style.paddingBottom=gap+'px';root.style.marginBottom=-gap+'px';
// changes by itself: checked every minute, and at once when the page is opened again
const turn=()=>{const d=london();if(d!==today){today=d;show(d)}};setInterval(turn,60000);document.addEventListener('visibilitychange',turn);
show(today);
})();
