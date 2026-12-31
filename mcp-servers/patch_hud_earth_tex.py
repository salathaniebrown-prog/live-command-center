from pathlib import Path

js_p = Path.home() / "projects/GIT-BASH/mcp-servers/hud.js"
txt = js_p.read_text()

tex_shader_code = """
const vsE = 'attribute vec3 p;attribute vec2 uv;uniform mat4 m;varying vec2 vUv;void main(){gl_Position=m*vec4(p,1.);vUv=uv;}';
const fsE = 'precision mediump float;varying vec2 vUv;uniform sampler2D uTex;void main(){vec4 t=texture2D(uTex,vUv);gl_FragColor=vec4(t.rgb*1.15+vec3(0.,0.04,0.08),0.92);}';
const prE = gl.createProgram();
gl.attachShader(prE, sh(gl.VERTEX_SHADER, vsE)); gl.attachShader(prE, sh(gl.FRAGMENT_SHADER, fsE));
gl.linkProgram(prE);
const ePos = gl.getAttribLocation(prE, 'p'), eUv = gl.getAttribLocation(prE, 'uv'), eM = gl.getUniformLocation(prE, 'm');

const sV = [], sI = [], R_SP = 1.24, LAT_B = 28, LON_B = 48;
for (let la = 0; la <= LAT_B; la++) {
  const v = la / LAT_B, phi = (0.5 - v) * Math.PI, y = Math.sin(phi) * R_SP, r = Math.cos(phi) * R_SP;
  for (let lo = 0; lo <= LON_B; lo++) {
    const u = lo / LON_B, th = (u - 0.5) * Math.PI * 2;
    sV.push(Math.cos(th) * r, y, Math.sin(th) * r, u, v);
  }
}
for (let la = 0; la < LAT_B; la++) {
  for (let lo = 0; lo < LON_B; lo++) {
    const a = la * (LON_B + 1) + lo, b = a + LON_B + 1;
    sI.push(a, b, a + 1, b, b + 1, a + 1);
  }
}
const ebV = gl.createBuffer(), ebI = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, ebV); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(sV), gl.STATIC_DRAW);
gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ebI); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(sI), gl.STATIC_DRAW);

let earthReady = false;
const eTex = gl.createTexture();
const eImg = new Image();
eImg.onload = () => {
  gl.bindTexture(gl.TEXTURE_2D, eTex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, eImg);
  earthReady = true;
};
eImg.src = '/earth.jpg';
"""

draw_earth_call = """
  if (earthReady) {
    gl.useProgram(prE);
    gl.uniformMatrix4fv(eM, false, m);
    gl.bindTexture(gl.TEXTURE_2D, eTex);
    gl.bindBuffer(gl.ARRAY_BUFFER, ebV);
    gl.vertexAttribPointer(ePos, 3, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(ePos);
    gl.vertexAttribPointer(eUv, 2, gl.FLOAT, false, 20, 12); gl.enableVertexAttribArray(eUv);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ebI);
    gl.drawElements(gl.TRIANGLES, sI.length, gl.UNSIGNED_SHORT, 0);
    gl.useProgram(pr);
  }
"""

if "prE" not in txt:
    txt = txt.replace("const lb = gl.createBuffer(), pb = gl.createBuffer();", "const lb = gl.createBuffer(), pb = gl.createBuffer();\n" + tex_shader_code)
    txt = txt.replace("  const m = mvp();\n  gl.uniformMatrix4fv(uM, false, m);", "  const m = mvp();\n" + draw_earth_call + "\n  gl.uniformMatrix4fv(uM, false, m);")
    js_p.write_text(txt)
    print("HUD_NASA_GIBS_EARTH_TEXTURE_PATCHED")
