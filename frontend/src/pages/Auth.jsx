import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Mail, Lock, User, GraduationCap, ShieldCheck, Sparkles, ArrowLeft } from "lucide-react";
import Avatar3D from "@/components/Avatar3D";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Checkbox } from "@/components/ui/checkbox";
import { toast } from "sonner";

export default function Auth() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const submit = async (e, mode) => {
    e.preventDefault();
    const data = new FormData(e.target);
    const email = (data.get("email") || "").trim();
    const password = data.get("password") || "";
    const name = (data.get("name") || "").trim();

    // Client-side email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      toast.error("Please enter a valid email address.");
      return;
    }

    if (password.length < 8) {
      toast.error("Password must be at least 8 characters long.");
      return;
    }

    setLoading(true);
    const backendUrl = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";
    const endpoint = mode === "signup" ? "/api/auth/signup" : "/api/auth/signin";

    try {
      const payload = mode === "signup" 
        ? { email, password, name: name || "Student" }
        : { email, password };

      const res = await fetch(`${backendUrl}${endpoint}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      const resData = await res.json();
      if (!res.ok) {
        throw new Error(resData.detail || "An error occurred during authentication.");
      }

      localStorage.setItem("aether_user", JSON.stringify({ 
        id: resData.id,
        email: resData.email, 
        name: resData.name, 
        at: Date.now() 
      }));

      toast.success(mode === "signup" ? "Account created successfully! Welcome to Aether." : "Signed in. Connecting to Aria…");
      navigate("/app");
    } catch (err) {
      toast.error(err.message || "Failed to authenticate.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      {/* Left: brand + avatar */}
      <div className="relative hidden lg:flex flex-col bg-[hsl(36_45%_94%)] overflow-hidden">
        <div className="absolute inset-0 bg-gradient-hero opacity-90" />
        <div className="relative z-10 px-10 pt-8 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2">
            <div className="h-9 w-9 rounded-xl bg-gradient-primary grid place-items-center"><GraduationCap className="h-5 w-5 text-primary-foreground"/></div>
            <div className="font-display text-xl text-ink">Aether<span className="text-accent">.</span></div>
          </Link>
          <Link to="/" className="text-xs font-mono uppercase tracking-[0.2em] text-ink/70 inline-flex items-center gap-1.5 hover:text-ink"><ArrowLeft className="h-3.5 w-3.5"/> Back</Link>
        </div>
        <div className="relative z-10 flex-1 flex items-center justify-center">
          <div className="relative w-[420px]">
            <Avatar3D variant="aria" speaking={false} listening height={460} showHalo />
          </div>
        </div>
        <div className="relative z-10 px-10 pb-10">
          <blockquote className="font-display text-2xl text-ink leading-snug max-w-md">“The first time my mother spoke to the college, it answered her in Bengali. She cried.”</blockquote>
          <div className="mt-3 text-sm text-muted-foreground">— Riya M., parent of admitted student</div>
        </div>
      </div>

      {/* Right: form */}
      <div className="relative flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">
          <Link to="/" className="lg:hidden inline-flex items-center gap-2 text-xs font-mono uppercase tracking-[0.2em] text-muted-foreground mb-6"><ArrowLeft className="h-3.5 w-3.5"/> Back</Link>
          <div className="overline">Campus credentials</div>
          <h1 className="mt-2 font-display text-4xl text-ink leading-tight">Welcome to <span className="text-primary">Aether</span>.</h1>
          <p className="mt-2 text-sm text-muted-foreground">Sign in with your campus email or create an account to start a conversation with your avatar receptionist.</p>

          <Tabs defaultValue="signin" className="mt-8">
            <TabsList className="grid grid-cols-2 w-full bg-muted">
              <TabsTrigger value="signin">Sign in</TabsTrigger>
              <TabsTrigger value="signup">Create account</TabsTrigger>
            </TabsList>

            <TabsContent value="signin" className="mt-6">
              <form onSubmit={(e)=>submit(e,"signin")} className="space-y-4">
                <Field icon={Mail} label="Email" name="email" type="email" placeholder="you@university.edu" />
                <Field icon={Lock} label="Password" name="password" type="password" placeholder="••••••••" />
                <div className="flex items-center justify-between text-sm">
                  <label className="inline-flex items-center gap-2 text-muted-foreground"><Checkbox /> Remember me</label>
                  <a className="text-primary hover:underline" href="#forgot">Forgot password?</a>
                </div>
                <Button disabled={loading} className="w-full h-11 bg-gradient-primary text-primary-foreground rounded-full shadow-elegant btn-skeu-press">
                  {loading ? "Signing in…" : (<span className="inline-flex items-center gap-2"><Sparkles className="h-4 w-4"/> Continue <ArrowRight className="h-4 w-4"/></span>)}
                </Button>
              </form>
            </TabsContent>

            <TabsContent value="signup" className="mt-6">
              <form onSubmit={(e)=>submit(e,"signup")} className="space-y-4">
                <Field icon={User} label="Full name" name="name" placeholder="Ada Lovelace" />
                <Field icon={Mail} label="Campus email" name="email" type="email" placeholder="you@university.edu" />
                <Field icon={Lock} label="Create password" name="password" type="password" placeholder="At least 8 characters" />
                <label className="flex items-start gap-2 text-xs text-muted-foreground">
                  <Checkbox className="mt-0.5" defaultChecked /> I agree to Aether's Terms and the Campus Data Charter (FERPA-aligned).
                </label>
                <Button disabled={loading} className="w-full h-11 bg-gradient-primary text-primary-foreground rounded-full shadow-elegant btn-skeu-press">
                  {loading ? "Creating…" : (<span className="inline-flex items-center gap-2"><Sparkles className="h-4 w-4"/> Create account <ArrowRight className="h-4 w-4"/></span>)}
                </Button>
              </form>
            </TabsContent>
          </Tabs>

          <div className="mt-6 flex items-center gap-3">
            <div className="hairline flex-1"/>
            <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-muted-foreground">or</span>
            <div className="hairline flex-1"/>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <button className="h-11 rounded-full border border-border bg-paper hover:bg-muted text-sm font-medium inline-flex items-center justify-center gap-2">SSO • SAML</button>
            <button className="h-11 rounded-full border border-border bg-paper hover:bg-muted text-sm font-medium inline-flex items-center justify-center gap-2">Magic link</button>
          </div>
          <div className="mt-8 flex items-center gap-2 text-xs text-muted-foreground">
            <ShieldCheck className="h-4 w-4 text-success"/> FERPA-aligned • AES-256 at rest • TLS 1.3 in transit
          </div>
        </div>
      </div>
    </div>
  );
}

function Field({ icon: Icon, label, name, type = "text", placeholder }) {
  return (
    <div>
      <Label className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">{label}</Label>
      <div className="mt-1.5 relative">
        <Icon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input name={name} type={type} placeholder={placeholder} required className="h-11 pl-9 bg-paper border-border" />
      </div>
    </div>
  );
}
