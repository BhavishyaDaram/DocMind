import type { ComponentType } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useTheme } from "../lib/theme";
import { AskIcon, DocMindLogo, EvaluationIcon, LibraryIcon, MoonIcon, OverviewIcon, SunIcon } from "./Icons";

interface NavItem {
  to: string;
  label: string;
  end?: boolean;
  icon: ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Overview", end: true, icon: OverviewIcon },
  { to: "/library", label: "Library", icon: LibraryIcon },
  { to: "/ask", label: "Ask", icon: AskIcon },
  { to: "/evaluation", label: "Evaluation", icon: EvaluationIcon },
];

export default function Layout() {
  const [theme, toggleTheme] = useTheme();

  return (
    <div className="flex min-h-full flex-col md:flex-row">
      <aside className="border-b border-line bg-panel px-4 py-3 md:sticky md:top-0 md:flex md:h-screen md:w-60 md:shrink-0 md:flex-col md:border-b-0 md:border-r md:px-4 md:py-6">
        <div className="flex items-center justify-between gap-4 md:block">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/15 text-accent">
              <DocMindLogo className="h-4 w-4" />
            </span>
            <div>
              <div className="text-base font-bold leading-tight tracking-tight">
                Doc<span className="text-accent">Mind</span>
              </div>
              <p className="hidden text-[11px] text-muted md:block">Document assistant</p>
            </div>
          </div>

          <button
            type="button"
            className="btn btn-quiet px-2.5 py-1.5 text-xs md:hidden"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? <SunIcon className="h-3.5 w-3.5" /> : <MoonIcon className="h-3.5 w-3.5" />}
            <span>{theme === "dark" ? "Light" : "Dark"}</span>
          </button>
        </div>

        <nav aria-label="Main navigation" className="mt-3 flex gap-1 overflow-x-auto md:mt-7 md:flex-1 md:flex-col">
          {NAV_ITEMS.map(({ to, label, end, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-accent/15 text-accent"
                    : "text-muted hover:bg-subtle hover:text-text"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="hidden border-t border-line pt-4 md:block">
          <button
            type="button"
            className="btn btn-quiet w-full justify-start text-xs font-medium"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? <SunIcon className="h-4 w-4 text-accent" /> : <MoonIcon className="h-4 w-4 text-accent" />}
            <span>{theme === "dark" ? "Light appearance" : "Dark appearance"}</span>
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 md:px-10 md:py-8">
        <Outlet />
      </main>
    </div>
  );
}
