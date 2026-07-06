import React, { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { BookOpen, Phone, BarChart3, Code2, Plug, Sparkles, GraduationCap, Menu, X, KeyRound, Mail, User as UserIcon, Lock } from "lucide-react";
import { cn } from "@/lib/utils";
import FloatingDecor from "@/components/FloatingDecor";
import { getToken, setToken, getUser, setUser, apiPost } from "@/lib/api";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";

const NAV = [
  { to: "/", label: "Overview" },
  { to: "/app", label: "Live Demo" },
  { to: "/telephony", label: "Telephony" },
  { to: "/analytics", label: "Analytics" },
  { to: "/api", label: "API" },
  { to: "/integrations", label: "Integrations" },
  { to: "/studio", label: "Prompt Studio" }
];

// Global states for Auth Modal triggers
let triggerShowAuthModalGlobal = () => {};

export function showAuthModal() {
  triggerShowAuthModalGlobal();
}

export const Nav = ({ user, onAuthChange, showAuth, setShowAuth }) => {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const loc = useLocation();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => setOpen(false), [loc.pathname]);

  const handleLogout = async () => {
    try {
      await apiPost("/api/v1/auth/logout");
    } catch (_) {}
    setToken(null);
    setUser(null);
    onAuthChange();
    toast.success("Signed out successfully.");
    window.dispatchEvent(new CustomEvent("aether_auth_logout"));
  };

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
          {NAV.map(n => (
            <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => cn(
              "px-3.5 py-2 rounded-full text-sm transition-colors",
              isActive ? "bg-ink text-cream" : "text-foreground/80 hover:text-ink hover:bg-muted"
            )}>{n.label}</NavLink>
          ))}
        </nav>
        <div className="hidden lg:flex items-center gap-2">
          {user ? (
            <div className="flex items-center gap-3">
              <span className="text-sm text-ink font-semibold">Hi, {user.full_name.split(' ')[0]}</span>
              <button onClick={handleLogout} className="text-xs font-semibold px-4 py-2 rounded-full border border-border bg-paper hover:bg-muted text-ink shadow-soft transition-all">
                Sign Out
              </button>
            </div>
          ) : (
            <button onClick={() => setShowAuth(true)} className="text-sm font-medium px-4 py-2 rounded-full bg-gradient-primary text-primary-foreground shadow-soft btn-skeu-press inline-flex items-center gap-2">
              <Sparkles className="h-4 w-4" /> Sign In
            </button>
          )}
        </div>
        <button className="lg:hidden p-2 rounded-lg border border-border bg-paper" onClick={() => setOpen(v => !v)}>
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>
      {open && (
        <div className="lg:hidden border-t border-border bg-paper/95 backdrop-blur-xl">
          <div className="px-5 py-4 flex flex-col gap-1">
            {NAV.map(n => (
              <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) => cn(
                "px-3 py-2.5 rounded-lg text-sm",
                isActive ? "bg-ink text-cream" : "text-foreground/80 hover:bg-muted"
              )}>{n.label}</NavLink>
            ))}
            <div className="h-px bg-border my-2" />
            {user ? (
              <div className="flex items-center justify-between px-3 py-2.5">
                <span className="text-sm text-ink font-semibold">Hi, {user.full_name}</span>
                <button onClick={handleLogout} className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-destructive text-destructive-foreground">Sign Out</button>
              </div>
            ) : (
              <button onClick={() => setShowAuth(true)} className="px-3 py-2.5 rounded-lg text-sm bg-gradient-primary text-primary-foreground text-center">Sign In</button>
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
          <div className="h-9 w-9 rounded-xl bg-gradient-primary grid place-items-center"><GraduationCap className="h-5 w-5 text-primary-foreground"/></div>
          <div className="font-display text-2xl text-ink">Aether<span className="text-accent">.</span></div>
        </div>
        <p className="mt-3 text-sm text-muted-foreground max-w-md">A telephony-native AI receptionist for universities — multilingual, 3D-embodied, and human-warm. Built for the rhythm of campus life.</p>
        <div className="mt-5 flex items-center gap-2">
          {["Twilio", "Groq", "Whisper", "ElevenLabs"].map(t => (
            <span key={t} className="text-[10px] font-mono uppercase tracking-[0.18em] px-2.5 py-1 rounded-full border border-border text-muted-foreground">{t}</span>
          ))}
        </div>
      </div>
      <div>
        <div className="overline mb-3">Product</div>
        <ul className="space-y-2 text-sm">
          <li><Link to="/app" className="hover:text-accent">Live Avatar</Link></li>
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
          <span className="flex items-center gap-1.5"><Phone className="h-3.5 w-3.5"/>+1 (415) ACADEMY</span>
          <span className="flex items-center gap-1.5"><BookOpen className="h-3.5 w-3.5"/>Docs</span>
          <span className="flex items-center gap-1.5"><BarChart3 className="h-3.5 w-3.5"/>Status: Nominal</span>
        </div>
      </div>
    </div>
  </footer>
);

export default function Layout({ children }) {
  const [user, setUserState] = useState(getUser());
  const [showAuth, setShowAuth] = useState(false);
  const [isSignUp, setIsSignUp] = useState(false);
  
  // Auth Form State
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    triggerShowAuthModalGlobal = () => setShowAuth(true);
    
    const handleUnauthorized = () => {
      setUserState(null);
      setShowAuth(true);
      toast.error("Please sign in to continue.");
    };

    window.addEventListener("aether_unauthorized", handleUnauthorized);
    return () => window.removeEventListener("aether_unauthorized", handleUnauthorized);
  }, []);

  const handleAuthChange = () => {
    setUserState(getUser());
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isSignUp) {
        if (password !== confirmPassword) {
          throw new Error("Passwords do not match");
        }
        await apiPost("/api/v1/auth/register", {
          email,
          password,
          confirm_password: confirmPassword,
          full_name: fullName,
          role: "student"
        });
        toast.success("Registration successful! Please sign in.");
        setIsSignUp(false);
      } else {
        const data = await apiPost("/api/v1/auth/login", { email, password });
        setToken(data.access_token);
        setUser(data.user);
        setUserState(data.user);
        setShowAuth(false);
        toast.success("Welcome back!");
        // Reload history or triggers custom events if active pages need it
        window.dispatchEvent(new CustomEvent("aether_auth_success"));
      }
    } catch (err) {
      toast.error(err.message || "Authentication failed. Please verify credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-x-hidden">
      <FloatingDecor />
      <Nav user={user} onAuthChange={handleAuthChange} showAuth={showAuth} setShowAuth={setShowAuth} />
      <main className="relative z-10">{children}</main>
      <Footer />

      {/* Auth Modal overlay */}
      {showAuth && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-ink/40 backdrop-blur-md transition-opacity">
          <div className="relative w-full max-w-md p-6 glass rounded-[1.75rem] border border-border shadow-elegant animate-in fade-in-50 zoom-in-95 duration-200">
            <button onClick={() => setShowAuth(false)} className="absolute top-4 right-4 p-1.5 rounded-full hover:bg-muted text-muted-foreground transition-all">
              <X className="h-5 w-5" />
            </button>
            <div className="text-center mb-6">
              <div className="h-10 w-10 mx-auto rounded-xl bg-gradient-primary grid place-items-center mb-3">
                <KeyRound className="h-5 w-5 text-primary-foreground" />
              </div>
              <h2 className="font-display text-2xl text-ink leading-tight">{isSignUp ? "Create Aether Account" : "Welcome to Aether"}</h2>
              <p className="text-sm text-muted-foreground mt-1">telephony-native conversational AI for campus reception</p>
            </div>

            <form onSubmit={handleAuthSubmit} className="space-y-4">
              {isSignUp && (
                <div className="space-y-1">
                  <Label htmlFor="fullname">Full Name</Label>
                  <div className="relative">
                    <UserIcon className="absolute left-3 top-2.5 h-4.5 w-4.5 text-muted-foreground" />
                    <Input id="fullname" value={fullName} onChange={e => setFullName(e.target.value)} placeholder="Alex Mercer" required className="pl-10" />
                  </div>
                </div>
              )}

              <div className="space-y-1">
                <Label htmlFor="email">Campus Email</Label>
                <div className="relative">
                  <Mail className="absolute left-3 top-2.5 h-4.5 w-4.5 text-muted-foreground" />
                  <Input id="email" type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="alex@university.edu" required className="pl-10" />
                </div>
              </div>

              <div className="space-y-1">
                <Label htmlFor="password">Password</Label>
                <div className="relative">
                  <Lock className="absolute left-3 top-2.5 h-4.5 w-4.5 text-muted-foreground" />
                  <Input id="password" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••••" required className="pl-10" />
                </div>
                {isSignUp && (
                  <p className="text-xs text-muted-foreground mt-1">Min 8 chars with uppercase, lowercase &amp; number</p>
                )}
              </div>

              {isSignUp && (
                <div className="space-y-1">
                  <Label htmlFor="confirmPassword">Confirm Password</Label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-2.5 h-4.5 w-4.5 text-muted-foreground" />
                    <Input id="confirmPassword" type="password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} placeholder="••••••••" required className="pl-10" />
                  </div>
                </div>
              )}

              <Button type="submit" disabled={loading} className="w-full rounded-xl py-2.5 bg-gradient-primary text-primary-foreground font-semibold shadow-soft btn-skeu-press">
                {loading ? "Please wait..." : isSignUp ? "Create Account" : "Sign In"}
              </Button>
            </form>

            <div className="mt-5 text-center text-xs text-muted-foreground">
              {isSignUp ? (
                <>Already have an account? <button onClick={() => setIsSignUp(false)} className="text-accent hover:underline font-semibold">Sign In</button></>
              ) : (
                <>New to Aether? <button onClick={() => setIsSignUp(true)} className="text-accent hover:underline font-semibold">Create Account</button></>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export { BookOpen, Phone, BarChart3, Code2, Plug };
