import { Image } from "antd";
import { useEffect, useState } from "react";
import { apiClient } from "../api/client";

export default function ProtectedImage({ path, width, height = 100 }: { path: string; width?: number; height?: number }) {
  const [src, setSrc] = useState<string>();
  useEffect(() => {
    let objectUrl: string | undefined;
    apiClient.get(path, { responseType: "blob" }).then((response) => {
      objectUrl = URL.createObjectURL(response.data); setSrc(objectUrl);
    });
    return () => { if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [path]);
  return <Image src={src} width={width} height={height} style={{ objectFit: "cover", borderRadius: 8 }} />;
}
