import { useEffect, useRef, useState, type ReactNode } from "react";
import { List, X } from "@phosphor-icons/react";

/** The pages of the header on a small screen: a button that opens a list right below it.
    `children` gets a function that closes the list and moves the keyboard on to the page. */
export function Menu({ children }: { children: (go: () => void) => ReactNode }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const press = (e: PointerEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      button.current?.focus();
    };
    document.addEventListener("pointerdown", press);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", press);
      document.removeEventListener("keydown", key);
    };
  }, [open]);

  const go = () => {
    setOpen(false);
    document.getElementById("main")?.focus({ preventScroll: true });
  };
  return (
    <div
      className="menu"
      ref={box}
      onBlur={(e) => e.relatedTarget && !e.currentTarget.contains(e.relatedTarget) && setOpen(false)}
    >
      <button ref={button} type="button" className="icon-btn" aria-label="Menu" aria-expanded={open} aria-controls="menu" onClick={() => setOpen(!open)}>
        {open ? <X size={18} aria-hidden /> : <List size={18} aria-hidden />}
      </button>
      <ul id="menu" className="menu-list wide" hidden={!open}>
        {children(go)}
      </ul>
    </div>
  );
}
