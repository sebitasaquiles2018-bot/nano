"""Build the offline inspection page from the assembled CAD exports.
Run python viewer.py. Requires NumPy, SciPy and trimesh. Print the source STLs,
not the quantized display meshes in the viewer.
"""
import base64, gzip, json
from pathlib import Path
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parent
PARTS = ['face', 'crown', 'crest-left', 'crest-right']

def encode(name):
    m = trimesh.load_mesh(ROOT / 'work' / 'assembled' / (name+'.stl'))
    # Connect face corners only across soft edges. A vertex can have multiple
    # independently smooth fans even on a single connected filleted body.
    neighbors = m.face_adjacency
    valid = m.face_adjacency_angles < np.radians(34)
    f = neighbors[valid]
    edges = m.face_adjacency_edges[valid]
    links = []
    for side in (0,1):
        ids = f[:,side]
        i = (m.faces[ids,:,None] == edges[:,None,:]).argmax(axis=1)
        links.append((3*ids[:,None]+i).ravel())
    size = m.faces.size
    graph=coo_matrix((np.ones(len(links[0]),dtype=np.uint8),tuple(links)),shape=(size,size))
    nv,ids=connected_components(graph,directed=False)
    p=np.empty((nv,3))
    p[ids]=m.triangles.reshape(-1,3)
    n=np.zeros((nv,3))
    np.add.at(n,ids,(m.face_normals[:,None,:]*m.face_angles[:,:,None]).reshape(-1,3))
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)
    # Fixed point at 1/128 mm precision. Deinterleave for gzip and delta-code indices.
    positions=np.rint(p*128).astype('<i2').tobytes()
    normals=np.rint(n*127).astype('i1').tobytes()
    indices=np.diff(ids,prepend=0).astype('<i4').tobytes()
    buf=positions+normals+bytes((-9*nv)%4)+indices
    blob=base64.b64encode(gzip.compress(buf,compresslevel=5,mtime=0)).decode()
    print(name,nv,len(ids)//3,len(blob),flush=True)
    return [nv,blob]

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Spartan helmet · 3D inspection</title><style>
*{box-sizing:border-box}body{margin:0;color:#f3eee5;background:#12191f;font:15px system-ui,sans-serif;overflow:hidden}
main{height:100dvh;min-height:280px;position:relative;isolation:isolate;background:radial-gradient(ellipse at 53% 44%,#39454b 0,#232e35 46%,#10171d 92%)}
canvas{width:100%;height:100%;display:block;touch-action:none;outline-offset:-4px;cursor:grab}canvas:active{cursor:grabbing}
header,footer{position:absolute;left:clamp(18px,4vw,64px);right:clamp(18px,4vw,64px);display:flex;align-items:center;justify-content:space-between;pointer-events:none}
header{top:clamp(20px,5vh,58px)}footer{bottom:clamp(17px,4vh,46px)}h1{font:normal clamp(26px,3.2vw,50px)/1.08 Georgia,serif;letter-spacing:-.035em;margin:7px 0}
small{font-size:10px;letter-spacing:.19em;text-transform:uppercase;color:#e7b784;font-weight:600}p{margin:0;color:#bcc7cb;font-size:13px}
nav,.tools{display:flex;pointer-events:auto;align-items:center;gap:4px}nav{padding:4px;background:#10181dcc;border:1px solid #ffffff20;border-radius:30px;box-shadow:0 4px 16px #0002}
button{appearance:none;border:0;font:500 13px system-ui;color:#d5dfe0;border-radius:22px;padding:10px 16px;background:transparent;cursor:pointer;white-space:nowrap}button:hover{background:#ffffff16}button:focus-visible,canvas:focus-visible{outline:2px solid #f4ba82}
button[aria-pressed=true]{color:#241c14;background:#f1c49c}.tools button{height:38px;min-width:38px;padding:0 10px;border:1px solid #ffffff29;background:#131d24b3}.tools button:hover{background:#40505a}
.tools button:first-child,.tools button:nth-child(2){font-size:20px}.tools button:last-child{margin-left:6px;padding:0 15px}
#msg{position:absolute;top:48%;left:50%;transform:translate(-50%,-50%);text-align:center;line-height:1.6;max-width:80%;pointer-events:none}
@media(max-width:850px){header{align-items:start;flex-direction:column;gap:8px}header h1{font-size:28px}nav{align-self:center}nav button{padding:8px 11px;font-size:12px}footer p{font-size:11px;max-width:145px}footer{bottom:15px}header{top:18px}}
@media(max-height:540px){header{top:10px;flex-direction:row}header h1{font-size:21px}header small,footer p{display:none}footer{bottom:10px;justify-content:end}nav button{font-size:11px;padding:6px 9px}.tools button{height:30px}}
@media(max-width:400px){nav button{padding:8px}.tools{gap:2px}footer p{max-width:110px}}
</style></head><body><main>
<canvas tabindex="0" aria-label="3D Spartan costume helmet. Drag to rotate, scroll or pinch to zoom. Arrow keys rotate and Home resets."></canvas>
<header><div><small>Costume study &nbsp; / &nbsp; 01</small><h1>Spartan helmet</h1></div>
<nav aria-label="Assembly"><button aria-pressed="true">Assembled</button><button aria-pressed="false">Shell</button><button aria-pressed="false">Crest</button><button aria-pressed="false">Exploded</button></nav></header>
<footer><p>Drag to rotate · Scroll or pinch to zoom</p><div class="tools"><button aria-label="Zoom out">−</button><button aria-label="Zoom in">+</button><button>Reset view</button></div></footer>
<div id="msg" role="status">Preparing the model…</div>
</main><script>
const source=GEOMETRY_DATA;
</script><script>
const canvas=document.querySelector('canvas'), msg=document.querySelector('#msg'), gl=canvas.getContext('webgl2',{antialias:true,alpha:true});
const nav=[...document.querySelectorAll('nav button')], controls=[...document.querySelectorAll('.tools button')];
let mode=0,yaw=.65,pitch=.085,zoom=1,parts=[],program;
function shader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
function init(){
program=gl.createProgram();
gl.attachShader(program,shader(gl.VERTEX_SHADER,`#version 300 es
layout(location=0) in vec3 pos;
layout(location=1) in vec3 norm;
uniform mat3 rot;
uniform vec3 offset;
uniform vec2 scale;
uniform float dist;
out vec3 normal,view;
out float shade;
uniform float shell;
void main(){
 vec3 p=rot*(pos/128.+offset);
 normal=rot*norm;
 vec3 local=pos/128.;
 vec3 radial=normalize(vec3(local.xy,max(0.,local.z)) + vec3(.0001));
 shade=mix(1.,mix(.065,1.,smoothstep(-.70,.05,dot(norm,radial))),shell);
 view=vec3(-p.xy,dist-p.z);
 gl_Position=vec4(p.xy*scale*dist,-p.z*1.7,dist-p.z);
}`));
gl.attachShader(program,shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;
in vec3 normal,view;
in float shade;
out vec4 pixel;
float lamp(vec3 n,vec3 L){return max(0.,dot(n,normalize(L)));}
float shine(vec3 r,vec3 L,float p){return pow(lamp(r,L),p);}
void main(){
 vec3 N=normalize(normal),V=normalize(view),R=reflect(-V,N);
 float facing=clamp(dot(N,V),0.,1.);
 vec3 k=vec3(-.75,.85,.75),b=vec3(.9,.35,.3),rim=vec3(-.3,.6,-.8);
 float diffuse=.075+.065*N.y+.77*lamp(N,k)+.28*lamp(N,b)+.25*lamp(N,rim);
 vec3 c=vec3(.60,.285,.108)*diffuse;
 c+=vec3(1.,.72,.43)*(.58*shine(R,k,12.)+.88*shine(R,k,65.)+.22*shine(R,b,22.));
 c+=vec3(.95,.85,.74)*(.98*shine(R,rim,12.)+.4*shine(R,vec3(.9,.14,-.75),33.));
 c+=vec3(.33,.33,.31)*pow(1.-facing,3.)*(.45+.55*max(N.y,0.));
 c+=vec3(.05,.03,.018)*max(0.,-N.y);
 c=1.-exp(-1.36*c*shade);
 pixel=vec4(pow(c,vec3(.45455)),1.);
}`));
gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
gl.useProgram(program);gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);
}
async function read([nv,data]){
 const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0));
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
 const buf=await new Response(stream).arrayBuffer(),index=new Uint32Array(buf,(9*nv+3)&~3);
 for(let i=1;i<index.length;i++)index[i]+=index[i-1];
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);
 function buffer(target,array){gl.bindBuffer(target,gl.createBuffer());gl.bufferData(target,array,gl.STATIC_DRAW)}
 buffer(gl.ARRAY_BUFFER,new Int16Array(buf,0,nv*3));gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.SHORT,false,0,0);
 buffer(gl.ARRAY_BUFFER,new Int8Array(buf,nv*6,nv*3));gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.BYTE,true,0,0);
 buffer(gl.ELEMENT_ARRAY_BUFFER,index);return {vao,count:index.length}
}
function draw(){
 if(!parts.length)return;
 const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio,2);
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}
 gl.viewport(0,0,canvas.width,canvas.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const c=Math.cos(yaw),s=Math.sin(yaw),a=Math.cos(pitch),b=Math.sin(pitch);
 const U=n=>gl.getUniformLocation(program,n),wide=w>850||h<540;
 const height=[330,247,165,455][mode],width=[282,280,236,295][mode];
 const frame=Math.min((h-(wide?86:188))/(height*1.18),(w-30)/(width*1.07))*zoom;
 gl.uniformMatrix3fv(U('rot'),false,[c,-s*b,s*a,s,c*b,-c*a,0,a,b]);
 gl.uniform2f(U('scale'),2*frame/w,2*frame/h);
 gl.uniform1f(U('dist'),1100);
 const center=[29,-14,114,42][mode];
 gl.viewport(0,wide?0:-Math.round(dpr*32),canvas.width,canvas.height);
 parts.forEach(({vao,count},i)=>{
 if((mode===1&&i>=2)||(mode===2&&i<2))return;
 const spread=mode===3?[0,0,-39,39][i]:0,lift=mode===3?[-55,0,65,65][i]:0;
 gl.uniform1f(U('shell'),i<2?1:0);gl.uniform3f(U('offset'),spread,mode===2?-17:0,lift-center);gl.bindVertexArray(vao);gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_INT,0);
 });
}
function reset(){yaw=mode===2?1.16:.65;pitch=mode===3?.18:.085;zoom=1;draw()}
function magnify(k){zoom=Math.max(.45,Math.min(3.8,zoom*k));draw()}
function turn(x,y){yaw+=x;pitch=Math.min(1.56,Math.max(-1.56,pitch+y));draw()}
nav.forEach((el,i)=>el.onclick=()=>{mode=i;nav.forEach((e,j)=>e.setAttribute('aria-pressed',j===i));reset()});
controls[0].onclick=()=>magnify(.83);controls[1].onclick=()=>magnify(1.2);controls[2].onclick=reset;
const pointers=new Map();
function span(){const [a,b]=[...pointers.values()];return Math.hypot(a[0]-b[0],a[1]-b[1])}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,[e.clientX,e.clientY])};
canvas.onpointermove=e=>{if(!pointers.has(e.pointerId))return;const old=pointers.get(e.pointerId),d=pointers.size===2?span():0;pointers.set(e.pointerId,[e.clientX,e.clientY]);if(d>0)magnify(span()/d);else turn((old[0]-e.clientX)*.009,(e.clientY-old[1])*.009)};
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>pointers.delete(e.pointerId);
canvas.onwheel=e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*.0014))};
canvas.ondblclick=reset;canvas.onkeydown=e=>{const fn={ArrowLeft:()=>turn(-.15,0),ArrowRight:()=>turn(.15,0),ArrowUp:()=>turn(0,.14),ArrowDown:()=>turn(0,-.14),Home:reset,'+':()=>magnify(1.2),'-':()=>magnify(.83)}[e.key];if(fn){e.preventDefault();fn()}};
window.addEventListener('resize',draw);
(async()=>{try{if(!gl)throw Error('WebGL 2 unavailable');init();parts=await Promise.all(source.map(read));draw();msg.hidden=true;document.documentElement.dataset.ready='yes'}catch(err){console.error(err);msg.textContent='This model needs WebGL 2 and gzip support. Open the file in a current browser with hardware acceleration enabled.'}})();
</script></body></html>"""

if __name__=='__main__':
    payload=[encode(name) for name in PARTS]
    (ROOT/'inspect.html').write_text(HTML.replace('GEOMETRY_DATA',json.dumps(payload,separators=(',',':'))),'utf-8')
