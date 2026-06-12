import Dashboard from "@/components/dashboard";

export const metadata = {
  title: "选股策略 - 一进二龙头猎手",
};

export default function StrategyPage() {
  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6">
      <Dashboard />
    </div>
  );
}
