import { useEffect, useRef } from "react";

/*
 * Fluted glass: a slow-moving light field seen through vertical reeded glass.
 * Each flute is a small cylindrical lens: it compresses and offsets what is behind it, splits the
 * color channels slightly toward its edges, and catches a thin highlight on one side.
 * Original WebGL2 implementation for ClaimBench. No dependencies.
 */

const VERTEX = `#version 300 es
in vec2 position;
void main() { gl_Position = vec4(position, 0.0, 1.0); }`;

const FRAGMENT = `#version 300 es
precision highp float;
uniform vec2 resolution;
uniform float time;
uniform float flutes;
uniform vec3 colorA;
uniform vec3 colorB;
uniform vec3 colorC;
uniform vec3 base;
out vec4 outColor;

// Light behind the glass: three drifting soft lights over a base tone.
vec3 field(vec2 p) {
  float t = time * 0.06;
  vec2 a = vec2(0.22 + 0.10 * sin(t * 1.3), 0.58 + 0.16 * cos(t * 0.9));
  vec2 b = vec2(0.62 + 0.12 * cos(t * 1.1), 0.38 + 0.14 * sin(t * 1.4));
  vec2 c = vec2(0.86 + 0.08 * sin(t * 0.7), 0.72 + 0.12 * cos(t * 1.2));
  float aspect = resolution.x / resolution.y;
  vec2 q = vec2(p.x * aspect, p.y);
  float la = exp(-5.0 * dot(q - vec2(a.x * aspect, a.y), q - vec2(a.x * aspect, a.y)));
  float lb = exp(-4.0 * dot(q - vec2(b.x * aspect, b.y), q - vec2(b.x * aspect, b.y)));
  float lc = exp(-7.0 * dot(q - vec2(c.x * aspect, c.y), q - vec2(c.x * aspect, c.y)));
  vec3 col = base;
  col = mix(col, colorA, clamp(la * 1.15, 0.0, 1.0));
  col = mix(col, colorB, clamp(lb * 1.05, 0.0, 1.0));
  col = mix(col, colorC, clamp(lc * 0.9, 0.0, 1.0));
  return col;
}

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void main() {
  vec2 uv = gl_FragCoord.xy / resolution;
  float x = uv.x * flutes;
  float cell = floor(x);
  float f = fract(x) - 0.5;              // -0.5 .. 0.5 across one flute
  float lens = f * f * 4.0;               // 0 at center, 1 at edges
  // Each flute magnifies a narrow slice behind it and shifts it toward its center.
  float slice = (cell + 0.5 + f * 0.35) / flutes;
  float bend = f * 0.06 * (1.0 + lens);
  float wobble = 0.01 * sin(uv.y * 3.0 + cell * 0.7 + time * 0.15);
  vec2 p = vec2(slice + bend, uv.y + wobble);
  // Chromatic split grows toward the flute edges.
  float split = 0.004 + 0.012 * lens;
  vec3 col;
  col.r = field(p + vec2(split, 0.0)).r;
  col.g = field(p).g;
  col.b = field(p - vec2(split, 0.0)).b;
  // Light and shade across the curved surface.
  float shade = 1.0 - 0.18 * smoothstep(0.0, 0.5, f) + 0.06 * smoothstep(-0.5, 0.0, -f);
  col *= shade;
  float highlight = smoothstep(0.38, 0.47, f) * (1.0 - smoothstep(0.47, 0.5, f));
  col += highlight * 0.10;
  float groove = smoothstep(0.47, 0.5, abs(f));
  col *= 1.0 - groove * 0.25;
  col += (hash(gl_FragCoord.xy + time) - 0.5) * 0.025;
  outColor = vec4(col, 1.0);
}`;

type Palette = { a: string; b: string; c: string; base: string };

// Switchyard's dither inks (cool greys and signal orange), seen through reeded glass instead.
const DARK: Palette = { a: "#343c47", b: "#1c2128", c: "#e8541c", base: "#0b0d10" };
const LIGHT: Palette = { a: "#98a2ae", b: "#ccd2d9", c: "#f07a45", base: "#eef0f3" };

function rgb(hex: string): [number, number, number] {
  const n = Number.parseInt(hex.slice(1), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

export function FlutedGlass({ dark, className }: { dark: boolean; className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const gl = canvas.getContext("webgl2", { antialias: false, premultipliedAlpha: false });
    if (!gl) {
      canvas.dataset.fallback = "true";
      return;
    }
    const compile = (type: number, source: string) => {
      const shader = gl.createShader(type)!;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      return shader;
    };
    const program = gl.createProgram()!;
    gl.attachShader(program, compile(gl.VERTEX_SHADER, VERTEX));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      canvas.dataset.fallback = "true";
      return;
    }
    gl.useProgram(program);
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const position = gl.getAttribLocation(program, "position");
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);

    const u = (name: string) => gl.getUniformLocation(program, name);
    const palette = dark ? DARK : LIGHT;
    gl.uniform3fv(u("colorA"), rgb(palette.a));
    gl.uniform3fv(u("colorB"), rgb(palette.b));
    gl.uniform3fv(u("colorC"), rgb(palette.c));
    gl.uniform3fv(u("base"), rgb(palette.base));

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let frame = 0;
    let visible = true;
    const start = performance.now();

    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
      const { width, height } = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.round(width * ratio));
      canvas.height = Math.max(1, Math.round(height * ratio));
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(u("resolution"), canvas.width, canvas.height);
      gl.uniform1f(u("flutes"), Math.max(10, Math.round(width / 46)));
    };
    const draw = (now: number) => {
      gl.uniform1f(u("time"), reduced ? 18 : (now - start) / 1000 + 18);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const loop = (now: number) => {
      if (visible) draw(now);
      frame = requestAnimationFrame(loop);
    };

    resize();
    const observer = new ResizeObserver(() => {
      resize();
      if (reduced) draw(performance.now());
    });
    observer.observe(canvas);
    const io = new IntersectionObserver(([entry]) => (visible = entry.isIntersecting));
    io.observe(canvas);
    if (reduced) draw(performance.now());
    else frame = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      io.disconnect();
      gl.deleteProgram(program);
      gl.deleteBuffer(buffer);
    };
  }, [dark]);

  return <canvas ref={canvasRef} className={className} aria-hidden="true" />;
}
