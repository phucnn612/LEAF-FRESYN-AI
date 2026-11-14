import { useEffect, useRef, useState } from "react";

/** Bề rộng thật của phần tử, để biểu đồ SVG vẽ theo điểm ảnh và chữ không bị co theo viewBox. */
export function useElementWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    setWidth(node.getBoundingClientRect().width);
    if (!("ResizeObserver" in window)) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  return [ref, width] as const;
}
