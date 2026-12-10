export const REPO = "https://github.com/sriram369/claimbench";
export const SITE = "https://claimbench-lake.vercel.app";
export const SWITCHYARD = "https://github.com/sriram369/switchyard";
export const code = (path: string) => `${REPO}/blob/main/${path}`;
export const tree = (path: string) => `${REPO}/tree/main/${path}`;

export function scrollToSection(id: string) {
  const go = () => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  if (window.location.hash && window.location.hash !== "#/") {
    window.location.hash = "/";
    window.setTimeout(go, 60);
  } else {
    go();
  }
}
