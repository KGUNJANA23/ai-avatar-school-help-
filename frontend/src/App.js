import { useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import Layout from "@/components/Layout";
import Landing from "@/pages/Landing";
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

function App() {
  return (
    <div className="App min-h-screen">
      <BrowserRouter>
        <ScrollTop />
        <Layout>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/app" element={<Conversation />} />
            <Route path="/telephony" element={<Telephony />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/api" element={<ApiDocs />} />
            <Route path="/integrations" element={<Integrations />} />
            <Route path="/studio" element={<PromptStudio />} />
          </Routes>
        </Layout>
        <Toaster position="bottom-right" />
      </BrowserRouter>
    </div>
  );
}

export default App;
