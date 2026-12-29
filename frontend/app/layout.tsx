import "@fontsource-variable/manrope";
import "@fontsource/barlow-condensed/800-italic.css";
import "./globals.css";
import "./study.css";
import "./sport.css";
export const metadata = {
  title: "Badminton AI Coach",
  description: "Phân tích video cầu lông cá nhân",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
