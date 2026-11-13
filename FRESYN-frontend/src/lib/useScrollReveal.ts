import { useEffect, useRef, useState } from "react";

/**
 * Hook kích hoạt hiệu ứng cuộn mượt (scroll reveal) dùng IntersectionObserver chuẩn.
 * Tôn trọng cài đặt prefers-reduced-motion của người dùng.
 * 
 * @param delay Độ trễ kích hoạt hiệu ứng (ms), dùng cho hiệu ứng so le (stagger).
 */
export function useScrollReveal<T extends HTMLElement = HTMLDivElement>(delay: number = 0) {
  const ref = useRef<T>(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    // Nếu người dùng bật cài đặt giảm chuyển động, hiển thị ngay không cần animation
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReducedMotion) {
      setIsVisible(true);
      return;
    }

    const node = ref.current;
    if (!node) return;

    // Trình duyệt không hỗ trợ IntersectionObserver thì hiện luôn
    if (!("IntersectionObserver" in window)) {
      setIsVisible(true);
      return;
    }

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsVisible(true);
          observer.unobserve(entry.target); // Chỉ kích hoạt 1 lần
        }
      },
      {
        threshold: 0.05,
        rootMargin: "0px 0px -20px 0px",
      },
    );

    observer.observe(node);

    return () => {
      observer.disconnect();
    };
  }, []);

  return {
    ref,
    isVisible,
    style: {
      transitionDuration: "600ms",
      transitionTimingFunction: "cubic-bezier(0.16, 1, 0.3, 1)",
      transitionDelay: `${delay}ms`,
    },
    className: `transition-all ${
      isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-5 pointer-events-none"
    }`,
  };
}

