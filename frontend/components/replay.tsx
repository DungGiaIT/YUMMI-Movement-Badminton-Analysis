"use client";
import { useRef, useState } from "react";
import { Play, X } from "lucide-react";
import { Button } from "@/components/ui/button";

export function Replay({ title, src }: { title: string; src: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const [speed, setSpeed] = useState(1);
  const [failed, setFailed] = useState(false);
  return (
    <>
      <Button
        onClick={() => {
          dialog.current?.showModal();
          video.current?.play().catch(() => {});
        }}
      >
        <Play />
        Xem lại
      </Button>
      <dialog
        ref={dialog}
        aria-label="Xem lại video phân tích"
        onClose={() => video.current?.pause()}
      >
        <div className="flex items-center justify-between gap-4">
          <b className="truncate">{title}</b>
          <button
            aria-label="Đóng"
            className="p-2 cursor-pointer"
            onClick={() => dialog.current?.close()}
          >
            <X />
          </button>
        </div>
        <video
          ref={video}
          controls
          playsInline
          preload="none"
          src={src}
          onRateChange={(e) => setSpeed(e.currentTarget.playbackRate)}
          onError={() => setFailed(true)}
        />
        {failed && (
          <p role="alert">
            Không phát được video. Hãy tải MP4 để xem trên máy.
          </p>
        )}
        <div className="speed">
          Tốc độ phát{" "}
          {[0.25, 0.5, 1, 1.5].map((rate) => (
            <button
              key={rate}
              aria-pressed={speed === rate}
              onClick={() => {
                if (video.current) video.current.playbackRate = rate;
              }}
            >
              {rate}×
            </button>
          ))}
        </div>
      </dialog>
    </>
  );
}
