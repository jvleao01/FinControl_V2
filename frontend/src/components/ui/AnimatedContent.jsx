// Adaptado do AnimatedContent do React Bits (https://reactbits.dev).
// O disparo usa IntersectionObserver no lugar do ScrollTrigger: os dados chegam depois
// da montagem e mudam a altura da pagina, o que deixaria as posicoes calculadas erradas.
import { gsap } from "gsap";
import { useLayoutEffect, useRef } from "react";

/** Faz o conteudo subir e aparecer, uma vez, ao entrar na tela. Com stagger, um filho por vez. */
export default function AnimatedContent({
  as: Tag = "div", distance = 28, direction = "vertical", reverse = false, duration = 0.6, ease = "power3.out",
  scale = 1, blur = 0, delay = 0, stagger = 0, threshold = 0.05, children, ...props
}) {
  const ref = useRef(null);

  useLayoutEffect(() => {
    const el = ref.current;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return undefined;
    const targets = stagger > 0 && el.children.length ? Array.from(el.children) : [el];
    const axis = direction === "horizontal" ? "x" : "y";
    const from = { [axis]: reverse ? -distance : distance, scale, opacity: 0 };
    const to = {
      [axis]: 0, scale: 1, opacity: 1, duration, ease, delay, stagger, paused: true,
      // Sem restos de transform, que mudariam o empilhamento dos elementos.
      clearProps: "transform,opacity,filter",
    };
    if (blur > 0) {
      from.filter = `blur(${blur}px)`;
      to.filter = "blur(0px)";
    }
    let tween;
    const context = gsap.context(() => {
      tween = gsap.fromTo(targets, from, { ...to, immediateRender: true });
    });
    const observer = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      observer.disconnect();
      tween.play();
    }, { rootMargin: `0px 0px -${threshold * 100}% 0px` });
    observer.observe(el);
    return () => {
      observer.disconnect();
      context.revert();
    };
  }, [distance, direction, reverse, duration, ease, scale, blur, delay, stagger, threshold]);

  return <Tag ref={ref} {...props}>{children}</Tag>;
}
