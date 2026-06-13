"use client";

import { useState, useRef, useEffect } from "react";
import Image, { ImageProps } from "next/image";

export interface LazyImageProps extends Omit<ImageProps, "onLoad"> {
  fallback?: React.ReactNode;
  loadingPlaceholder?: React.ReactNode;
}

export function LazyImage({
  fallback,
  loadingPlaceholder,
  className,
  ...props
}: LazyImageProps) {
  const [isLoaded, setIsLoaded] = useState(false);
  const [isInView, setIsInView] = useState(false);
  const imgRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setIsInView(true);
            observer.disconnect();
          }
        });
      },
      { rootMargin: "100px" }
    );

    if (imgRef.current) {
      observer.observe(imgRef.current);
    }

    return () => observer.disconnect();
  }, []);

  const handleLoad = () => {
    setIsLoaded(true);
  };

  if (!isInView) {
    return (
      <div ref={imgRef} className={className}>
        {loadingPlaceholder || fallback || <div className="w-full h-full bg-muted animate-pulse" />}
      </div>
    );
  }

  return (
    <div className={className}>
      {!isLoaded && (loadingPlaceholder || fallback || <div className="w-full h-full bg-muted animate-pulse" />)}
      <Image
        {...props}
        onLoad={handleLoad}
        className={`transition-opacity duration-300 ${
          isLoaded ? "opacity-100" : "opacity-0"
        } ${className || ""}`}
      />
    </div>
  );
}
