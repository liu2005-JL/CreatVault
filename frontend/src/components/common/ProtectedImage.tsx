import { useState, useEffect } from 'react';
import { resourcesApi } from '../../api/client';

interface Props {
  resourceId: number;
  alt: string;
  className?: string;
}

export default function ProtectedImage({ resourceId, alt, className }: Props) {
  const [src, setSrc] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    resourcesApi
      .getDownloadUrl(resourceId)
      .then(({ data }) => {
        if (!cancelled) setSrc(data.download_url);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [resourceId]);

  if (!src) return null;

  return <img src={src} alt={alt} className={className} loading="lazy" />;
}
