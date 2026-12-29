import { useState, useEffect } from "react";
import {
  ArrowRight,
  ArrowLeftRight,
  CloudUpload,
  Check,
  Video,
  Clock,
  Timer,
  TrendingUp,
  Footprints,
  X,
  ChevronRight,
  Play,
  Trash2,
  Download,
} from "lucide-react";
import { api, Clip, fmt, phases, active } from "@/lib/api";
import { Replay } from "./replay";

export function clock(t: number) {
  return (
    Math.floor(t / 60)
      .toString()
      .padStart(2, "0") +
    ":" +
    Math.floor(t % 60)
      .toString()
      .padStart(2, "0")
  );
}
export function thumb(c: Clip) {
  return (
    api + "/videos/" + c.id + "/frame?t=" + Math.min(2, c.duration_s * 0.3)
  );
}
export function Thumb({ c }: { c: Clip }) {
  return (
    <span className="thumb">
      <img loading="lazy" alt="" src={thumb(c)} />
      <small>▶ {clock(c.duration_s)}</small>
    </span>
  );
}
export function Upload({
  busy,
  percent,
  cancel,
  send,
}: {
  busy: boolean;
  percent: number | null;
  cancel: () => void;
  send: (file: File, title: string) => void;
}) {
  const [file, pick] = useState<File>(),
    [url, setUrl] = useState(""),
    [duration, seconds] = useState(0),
    [title, name] = useState(
      "Phiên tập " + new Date().toLocaleDateString("vi-VN"),
    );
  useEffect(() => {
    seconds(0);
    if (!file) {
      setUrl("");
      return;
    }
    const u = URL.createObjectURL(file);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return (
    <div className="stack narrow">
      <p>
        Tải lên video trận hoặc buổi tập để phân tích di chuyển và hiệu suất.
      </p>
      <label
        className="filedrop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (!busy) pick(e.dataTransfer.files[0]);
        }}
      >
        <CloudUpload size={48} />
        <strong>Kéo thả video vào đây</strong>
        <span>
          hoặc <b>chọn tệp</b> từ thiết bị
        </span>
        <input
          type="file"
          hidden
          disabled={busy}
          accept=".mov,.avi,.mkv,.mp4"
          onChange={(e) => {
            pick(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
      </label>
      {file && (
        <div className="tile row">
          {url && (
            <video
              src={url}
              muted
              preload="metadata"
              onLoadedMetadata={(e) => seconds(e.currentTarget.duration)}
              style={{ width: "33%", borderRadius: 8 }}
            />
          )}
          <div className="min-w-0 flex-1">
            <b className="block truncate">{file.name}</b>
            {duration > 0 && clock(duration)} ·{" "}
            {(file.size / 1048576).toFixed(1)} MB
          </div>
          <button
            aria-label="Bỏ video"
            disabled={busy}
            onClick={() => pick(undefined)}
          >
            <X />
          </button>
        </div>
      )}
      <div className="hint stack">
        <strong>Yêu cầu video</strong>
        {[
          "Camera cố định, đánh đơn",
          "Thấy đủ vạch và bốn góc sân",
          "Khuyến nghị từ 720p / 30 FPS",
        ].map((t) => (
          <span className="row" key={t}>
            <Check />
            {t}
          </span>
        ))}
        <small>
          MP4, MOV, MKV, AVI · 360p–4K · 10–120 FPS · 0,5 giây–2 giờ. Chỉ tải
          video bạn có quyền sử dụng.
        </small>
      </div>
      <label>
        Tên phiên tập
        <input
          value={title}
          maxLength={100}
          onChange={(e) => name(e.target.value)}
        />
      </label>
      <button
        className="cta"
        disabled={!file || busy || !title.trim()}
        onClick={() => file && send(file, title.trim())}
      >
        {busy ? "Đang tải " + (percent ?? 0) + "%" : "Tiếp tục"} <ArrowRight />
      </button>
      {busy && <button onClick={cancel}>Hủy tải</button>}
    </div>
  );
}

export function Welcome() {
  return (
    <section className="welcome">
      <div>
        <b>PHÂN TÍCH AI</b>
        <h2>
          Phân tích
          <br />
          <em>di chuyển</em>
        </h2>
        <p>
          Từ video toàn sân, phân tích di chuyển, phạm vi hoạt động và hiệu quả
          bao sân.
        </p>
      </div>
      <div className="illustration" />
      <a className="cta" href="#upload">
        <Video /> Phân tích video mới <ArrowRight />
      </a>
    </section>
  );
}
export function Sessions({
  clips,
  recent,
  chosen,
  choose,
  open,
  remove,
  pose,
  busy,
}: {
  clips: Clip[];
  recent: boolean;
  chosen: string[];
  choose: (ids: string[]) => void;
  open: (id: string) => void;
  remove: (c: Clip) => void;
  pose: (id: string) => void;
  busy: boolean;
}) {
  const [limit, more] = useState(8);
  return (
    <div className="stack">
      {recent ? (
        <div className="spread">
          <h3 className="slant">Phiên tập gần đây</h3>
          <a className="row blue" href="#history">
            Xem tất cả <ChevronRight size={16} />
          </a>
        </div>
      ) : (
        <>
          <p>Quản lý và so sánh các phiên phân tích.</p>
          <div className="spread">
            <a href="#upload" className="mini">
              <Video /> Video mới
            </a>
            <a className="mini" href="#progress">
              <TrendingUp /> Tiến bộ
            </a>
          </div>
        </>
      )}
      {clips.length === 0 && (
        <div className="tile stack center">
          <Play />
          Chưa có phiên tập. Hãy tải video đánh đơn đầu tiên.
        </div>
      )}
      {clips.slice(0, recent ? 3 : limit).map((c) => {
        const a = c.analysis,
          s = a?.summary,
          selected = chosen.includes(c.id);
        return (
          <section
            key={c.id}
            className={"session tile " + (selected ? "chosen" : "")}
          >
            <div className="row">
              {!recent && (
                <input
                  aria-label={"Chọn " + (c.title || c.name)}
                  type="checkbox"
                  checked={selected}
                  disabled={
                    a?.state !== "done" || (!selected && chosen.length === 2)
                  }
                  onChange={() =>
                    choose(
                      selected
                        ? chosen.filter((x) => x !== c.id)
                        : [...chosen, c.id],
                    )
                  }
                />
              )}
              <button className="sessionmain" onClick={() => open(c.id)}>
                <Thumb c={c} />
                <div className="min-w-0">
                  <strong className="block truncate">
                    {c.title || c.name}
                  </strong>
                  <span className="row">
                    <Clock size={14} />
                    {(a?.settings.day || c.created_at.slice(0, 10))
                      .split("-")
                      .reverse()
                      .join("/")}
                  </span>
                  {recent && s ? (
                    <div className="quick">
                      <span>
                        <Footprints />
                        Quãng đường<b>{fmt(s.distance_m, 1)} m</b>
                      </span>
                      <span>
                        <Timer />
                        Phản ứng<b>{fmt(s.reaction_s, 2)} s</b>
                      </span>
                    </div>
                  ) : (
                    <span className={a?.state === "done" ? "ok" : "blue"}>
                      {a?.state === "done"
                        ? "✓ Đã phân tích"
                        : a
                          ? phases[a.state] +
                            (active(a) ? " " + a.progress + "%" : "")
                          : "Thiết lập sân"}
                    </span>
                  )}
                </div>
              </button>
            </div>
            {!recent && (
              <details>
                <summary>
                  Tùy chọn · {c.width} × {c.height} · {fmt(c.fps, 1)} FPS
                </summary>
                <div className="controls">
                  {c.status === "complete" ? (
                    <>
                      <Replay
                        title={c.name}
                        src={api + "/videos/" + c.id + "/files/annotated.mp4"}
                      />
                      {["annotated.mp4", "coordinates.csv"].map((f) => (
                        <a
                          key={f}
                          className="row"
                          href={api + "/videos/" + c.id + "/files/" + f}
                        >
                          <Download />
                          {f}
                        </a>
                      ))}
                    </>
                  ) : (
                    <button
                      disabled={
                        busy || ["queued", "running"].includes(c.status)
                      }
                      onClick={() => pose(c.id)}
                    >
                      {["queued", "running"].includes(c.status)
                        ? "Đang xử lý pose"
                        : "Chỉ xem pose"}
                    </button>
                  )}
                  <button
                    className="row"
                    disabled={
                      active(a) || ["queued", "running"].includes(c.status)
                    }
                    onClick={() => remove(c)}
                  >
                    <Trash2 /> Xóa
                  </button>
                </div>
              </details>
            )}
          </section>
        );
      })}
      {!recent && clips.length > limit && (
        <button onClick={() => more(limit + 8)}>Xem thêm</button>
      )}
      {!recent && (
        <>
          <div className="hint">
            Chọn 2 phiên đã phân tích để so sánh · {chosen.length}/2
          </div>
          <button
            className="cta"
            disabled={chosen.length !== 2}
            onClick={() => (location.hash = "progress")}
          >
            <ArrowLeftRight /> So sánh phiên
          </button>
        </>
      )}
    </div>
  );
}
