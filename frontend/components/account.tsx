"use client";
import { useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Eye,
  EyeOff,
  Lock,
  Mail,
  UserRound,
  Database,
  ShieldCheck,
  LogOut,
} from "lucide-react";
import { Shuttle } from "./court";
import { post, User } from "@/lib/api";

export function Brand() {
  return (
    <a href="#overview" className="wordmark">
      <Shuttle />
      <span>
        Badminton <b>AI Coach</b>
      </span>
    </a>
  );
}
function Secret({ repeat = false }: { repeat?: boolean }) {
  const [show, toggle] = useState(false);
  return (
    <div className="entry">
      <Lock />
      <input
        aria-label={repeat ? "Xác nhận mật khẩu" : "Mật khẩu"}
        required
        name={repeat ? "repeat" : "password"}
        minLength={8}
        maxLength={256}
        autoComplete={repeat ? "new-password" : "current-password"}
        type={show ? "text" : "password"}
        placeholder={repeat ? "Nhập lại mật khẩu" : "Mật khẩu"}
      />
      <button
        type="button"
        aria-label={show ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
        onClick={() => toggle(!show)}
      >
        {show ? <EyeOff /> : <Eye />}
      </button>
    </div>
  );
}
export function Account({
  me,
  change,
}: {
  me: User | null;
  change: (u: User | null) => void;
}) {
  const [create, setCreate] = useState(false),
    [error, msg] = useState(""),
    [busy, setBusy] = useState(false),
    [hand, setHand] = useState(me?.hand || "unset");
  const form = (
    <form
      className="stack"
      onSubmit={async (e) => {
        e.preventDefault();
        const data = Object.fromEntries(new FormData(e.currentTarget));
        if (create && data.password !== data.repeat) {
          msg("Hai mật khẩu chưa khớp.");
          return;
        }
        delete data.repeat;
        msg("");
        setBusy(true);
        try {
          const u = await post(
            me ? "/auth/profile" : create ? "/auth/register" : "/auth/login",
            me ? { ...data, hand } : data,
          );
          change(u);
          if (me) msg("Đã lưu hồ sơ.");
        } catch (err) {
          msg((err as Error).message);
        } finally {
          setBusy(false);
        }
      }}
    >
      {(create || me) && (
        <label>
          Họ và tên
          <div className="entry">
            <UserRound />
            <input
              name="name"
              required
              maxLength={60}
              defaultValue={me?.name}
              placeholder="Nhập họ và tên"
            />
          </div>
        </label>
      )}
      {me ? (
        <>
          <div>Tay thuận (tùy chọn)</div>
          <div className="segments">
            {(["left", "right", "unset"] as const).map((h, i) => (
              <button
                type="button"
                key={h}
                aria-pressed={hand === h}
                onClick={() => setHand(h)}
              >
                {["Tay trái", "Tay phải", "Bỏ chọn"][i]}
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          <label>
            {create && "Email"}
            <div className="entry">
              <Mail />
              <input
                required
                name="email"
                autoComplete="email"
                type="email"
                aria-label="Email"
                placeholder="Email"
              />
            </div>
          </label>
          {create && <b>Mật khẩu · Tối thiểu 8 ký tự</b>}
          <Secret />
          {create && (
            <>
              <b>Xác nhận mật khẩu</b>
              <Secret repeat />
            </>
          )}
        </>
      )}
      {error && <p role="status">{error}</p>}
      <button className="cta" disabled={busy}>
        {me ? "Lưu hồ sơ" : create ? "Tạo tài khoản" : "Đăng nhập"}{" "}
        <ArrowRight />
      </button>
      {!me && (
        <button
          type="button"
          className="authswitch"
          onClick={() => {
            setCreate(!create);
            msg("");
          }}
        >
          {create ? "Đã có tài khoản? " : "Chưa có tài khoản? "}
          <b>{create ? "Đăng nhập ngay" : "Tạo tài khoản"}</b>
        </button>
      )}
    </form>
  );
  if (me)
    return (
      <div className="stack profile">
        <div className="tile row">
          <span className="portrait">{me.name.slice(0, 1).toUpperCase()}</span>
          <div>
            <h2>{me.name}</h2>
            {me.email}
          </div>
        </div>
        <section className="tile">
          <h3>
            <UserRound /> Thông tin cá nhân
          </h3>
          {form}
        </section>
        <details className="tile">
          <summary>
            <ShieldCheck /> Quyền riêng tư
          </summary>
          <p>
            Chỉ tài khoản của bạn truy cập được các phiên tập đã liên kết. Video
            và báo cáo được lưu trên máy chủ của ứng dụng.
          </p>
        </details>
        <a className="tile row" href="#history">
          <Database />
          Quản lý dữ liệu và xóa video
        </a>
        <button
          className="tile row"
          onClick={async () => {
            try {
              await post("/auth/logout", {});
              change(null);
            } catch {
              msg("Không thể đăng xuất.");
            }
          }}
        >
          <LogOut /> Đăng xuất
        </button>
      </div>
    );
  return (
    <div className={"authpage " + (create ? "register" : "")}>
      <div className="authbox">
        <div className="authbrand">
          {create && (
            <button aria-label="Quay lại" onClick={() => setCreate(false)}>
              <ArrowLeft />
            </button>
          )}
          <Brand />
        </div>
        <div
          role="img"
          aria-label="Vận động viên cầu lông"
          className="athlete"
        />
        <div className="authcontent">
          <h1>{create ? "Tạo tài khoản" : "Đăng nhập"}</h1>
          <p>
            {create
              ? "Lưu video và theo dõi quá trình tập luyện của bạn."
              : "Đăng nhập để phân tích video và theo dõi tiến bộ qua từng buổi tập."}
          </p>
          {form}
        </div>
      </div>
    </div>
  );
}
