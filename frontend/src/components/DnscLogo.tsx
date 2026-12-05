type DnscLogoProps = {
  size?: number;
  className?: string;
};

export function DnscLogo({ size = 48, className = "" }: DnscLogoProps) {
  return (
    <img
      src="/images/dnsc-logo.png"
      alt="Davao del Norte State College Official Logo"
      width={size}
      height={size}
      className={`shrink-0 object-contain ${className}`}
      style={{ width: size, height: size }}
    />
  );
}
