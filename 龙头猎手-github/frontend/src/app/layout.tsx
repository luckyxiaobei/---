import type { Metadata } from "next";
import "./globals.css";
import Nav from "@/components/nav";
import NotificationToast from "@/components/notification-toast";

export const metadata: Metadata = {
  title: "一进二龙头猎手",
  description: "A股短线情绪量化系统",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh-CN">
      <body>
        <Nav />
        <main className="pb-16 md:pt-14">{children}</main>
        <NotificationToast />
      </body>
    </html>
  );
}
