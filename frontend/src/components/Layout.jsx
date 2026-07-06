import React, { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { BookOpen, Phone, BarChart3, Code2, Plug, Sparkles, GraduationCap, Menu, X } from "lucide-react";
import { cn } from "@/lib/utils";
import FloatingDecor from "@/components/FloatingDecor";
import { toast } from "sonner";

const NAV = [
  { to: "/", label: "Overview" },
  { to: "/app", label: "Live Demo" },
  { to: "/telephony", label: "Telephony" },
  { to: "/analytics", label: "Analytics" },
  { to: "/api", label: "API" },
  { to: "/integrations", label: "Integrations" },
  { to: "/studio", label: "Prompt Studio" }
];

export const Nav = () => {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [user, setUser] = useState(null);
  const loc = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("aether_user");
      setUser(saved ? JSON.parse(saved) : null);
    } catch (_) {
      setUser(null);
    }
  }, [loc.pathname]);

  const handleSignOut = () => {
    localStorage.removeItem("aether_user");
    setUser(null);
    toast.info("Signed out successfully.");
    navigate("/");
  };

  useEffect(() => setOpen(false), [loc.pathname]);

  const visibleNav = user ? NAV : NAV.filter(n => n.to === "/");

  return (
    <header className={cn(
      "sticky top-0 z-40 transition-all",
      scrolled ? "backdrop-blur-xl bg-paper/70 border-b border-border" : "bg-transparent"
    )}>
      <div className="mx-auto max-w-7xl px-5 sm:px-8 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 group">
          <div className="relative h-9 w-9 rounded-xl bg-gradient-primary grid place-items-center shadow-soft">
            <GraduationCap className="h-5 w-5 text-primary-foreground" />
            <span className="absolute -bottom-1 -right-1 h-3 w-3 rounded-full bg-accent border-2 border-paper" />
          </div>
          <div className="leading-tight">
            <div className="font-display text-xl text-ink">Aether<span className="text-accent">.</span></div>
            <div className="text-[10px] font-mono uppercase tracking-[0.22em] text-muted-foreground -mt-0.5">Campus Voice AI</div>
          </div>
        </Link>
        <nav className="hidden lg:flex items-center gap-1">
          {visibleNav.map(n => (
            <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => cn(
              "px-3.5 py-2 rounded-full text-sm transition-colors",
              isActive ? "bg-ink text-cream" : "text-foreground/80 hover:text-ink hover:bg-muted"
            )}>{n.label}</NavLink>
          ))}
        </nav>
        <div className="hidden lg:flex items-center gap-2">
          {user ? (
            <div className="flex items-center gap-3">
              <div className="h-8 w-8 rounded-full bg-gradient-primary text-primary-foreground grid place-items-center font-mono text-xs font-semibold shadow-soft" title={user.email}>
                {(user.name || "Student").split(" ").map(s => s[0]).join("")}
              </div>
              <button onClick={handleSignOut} className="text-sm font-medium px-4 py-2 rounded-full border border-border bg-paper hover:bg-muted text-foreground transition-all">Sign out</button>
            </div>
          ) : (
            <>
              <Link to="/auth" className="text-sm font-medium px-3 py-2 rounded-full text-foreground/80 hover:text-ink">Sign in</Link>
              <Link to="/auth" className="text-sm font-medium px-4 py-2 rounded-full bg-gradient-primary text-primary-foreground shadow-soft btn-skeu-press inline-flex items-center gap-2">
                <Sparkles className="h-4 w-4" /> Try Demo
              </Link>
            </>
          )}
        </div>
        <button className="lg:hidden p-2 rounded-lg border border-border bg-paper" onClick={() => setOpen(v => !v)}>
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>
      {open && (
        <div className="lg:hidden border-t border-border bg-paper/95 backdrop-blur-xl">
          <div className="px-5 py-4 flex flex-col gap-1">
            {visibleNav.map(n => (
              <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => cn(
                "px-3 py-2.5 rounded-lg text-sm",
                isActive ? "bg-ink text-cream" : "text-foreground/80 hover:bg-muted"
              )}>{n.label}</NavLink>
            ))}
            <div className="h-px bg-border my-2" />
            {user ? (
              <div className="flex items-center justify-between px-3 py-2">
                <span className="text-sm font-medium text-ink">{user.name || "Student"}</span>
                <button onClick={handleSignOut} className="text-xs px-3 py-1.5 rounded-full border border-border bg-paper hover:bg-muted">Sign out</button>
              </div>
            ) : (
              <>
                <Link to="/auth" className="px-3 py-2.5 rounded-lg text-sm hover:bg-muted">Sign in</Link>
                <Link to="/auth" className="px-3 py-2.5 rounded-lg text-sm bg-gradient-primary text-primary-foreground">Try Demo</Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
};

export const Footer = () => (
  <footer className="mt-24 border-t border-border bg-paper/60 backdrop-blur-sm">
    <div className="mx-auto max-w-7xl px-6 py-12 grid md:grid-cols-4 gap-10">
      <div className="md:col-span-2">
        <div className="flex items-center gap-2">
          <div className="h-9 w-9 rounded-xl bg-gradient-primary grid place-items-center"><GraduationCap className="h-5 w-5 text-primary-foreground" /></div>
          <div className="font-display text-2xl text-ink">Aether<span className="text-accent">.</span></div>
        </div>
        <p className="mt-3 text-sm text-muted-foreground max-w-md">A telephony-native AI receptionist for universities — multilingual, 3D-embodied, with welcoming robot warmth. Built for the rhythm of campus life.</p>
        <div className="mt-5 flex items-center gap-2">
          {["Twilio", "Groq", "Whisper", "ElevenLabs"].map(t => (
            <span key={t} className="text-[10px] font-mono uppercase tracking-[0.18em] px-2.5 py-1 rounded-full border border-border text-muted-foreground">{t}</span>
          ))}
        </div>
      </div>
      <div>
        <div className="overline mb-3">Product</div>
        <ul className="space-y-2 text-sm">
          <li><Link to="/app" className="hover:text-accent">Robot Avatar</Link></li>
          <li><Link to="/telephony" className="hover:text-accent">Telephony Engine</Link></li>
          <li><Link to="/analytics" className="hover:text-accent">Analytics</Link></li>
          <li><Link to="/api" className="hover:text-accent">API & SDK</Link></li>
          <li><Link to="/integrations" className="hover:text-accent">Integrations</Link></li>
          <li><Link to="/studio" className="hover:text-accent">Prompt Studio</Link></li>
        </ul>
      </div>
      <div>
        <div className="overline mb-3">For Campuses</div>
        <ul className="space-y-2 text-sm">
          <li>Admissions</li>
          <li>Student Helpdesk</li>
          <li>Financial Aid</li>
          <li>Alumni Relations</li>
          <li>Hostel & Transport</li>
        </ul>
      </div>
    </div>
    <div className="border-t border-border">
      <div className="mx-auto max-w-7xl px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="text-xs text-muted-foreground">© 2026 Aether Campus AI — Built with chalk dust and gradient descent.</div>
        <div className="flex items-center gap-4 text-xs text-muted-foreground">
          <span className="flex items-center gap-1.5"><Phone className="h-3.5 w-3.5" />+1 (415) ACADEMY</span>
          <span className="flex items-center gap-1.5"><BookOpen className="h-3.5 w-3.5" />Docs</span>
          <span className="flex items-center gap-1.5"><BarChart3 className="h-3.5 w-3.5" />Status: Nominal</span>
        </div>
      </div>
    </div>
  </footer>
);

export default function Layout({ children }) {
  const loc = useLocation();
  const hideChrome = loc.pathname === "/auth";
  return (
    <div className="relative min-h-screen overflow-x-hidden">
      <FloatingDecor />
      {!hideChrome && <Nav />}
      <main className="relative z-10">{children}</main>
      {!hideChrome && <Footer />}
    </div>
  );
}

// re-export icons used elsewhere
export { BookOpen, Phone, BarChart3, Code2, Plug };