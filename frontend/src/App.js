import { useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, useLocation, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import Layout from "@/components/Layout";
import Landing from "@/pages/Landing";
import Auth from "@/pages/Auth";
import Conversation from "@/pages/Conversation";
import Telephony from "@/pages/Telephony";
import Analytics from "@/pages/Analytics";
import ApiDocs from "@/pages/ApiDocs";
import Integrations from "@/pages/Integrations";
import PromptStudio from "@/pages/PromptStudio";

function ScrollTop() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo({ top: 0, behavior: "instant" }); }, [pathname]);
  return null;
}

function ProtectedRoute({ children }) {
  const user = localStorage.getItem("aether_user");
  if (!user) {
    return <Navigate to="/auth" replace />;
  }
  return children;
}

function App() {
  return (
    <div className="App min-h-screen">
      <BrowserRouter>
        <ScrollTop />
        <Layout>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/auth" element={<Auth />} />
            <Route path="/app" element={<ProtectedRoute><Conversation /></ProtectedRoute>} />
            <Route path="/telephony" element={<ProtectedRoute><Telephony /></ProtectedRoute>} />
            <Route path="/analytics" element={<ProtectedRoute><Analytics /></ProtectedRoute>} />
            <Route path="/api" element={<ProtectedRoute><ApiDocs /></ProtectedRoute>} />
            <Route path="/integrations" element={<ProtectedRoute><Integrations /></ProtectedRoute>} />
            <Route path="/studio" element={<ProtectedRoute><PromptStudio /></ProtectedRoute>} />
          </Routes>
        </Layout>
        <Toaster position="bottom-right" />
      </BrowserRouter>
    </div>
  );
}

export default App;
