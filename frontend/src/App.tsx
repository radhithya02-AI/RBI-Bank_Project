/** The list of pages. */
import { Route, Routes } from "react-router";
import { Layout } from "./components/Layout";
import { PageTitle } from "./components/ui";
import { About } from "./pages/About";
import { Audit } from "./pages/Audit";
import { CasePage } from "./pages/CasePage";
import { Checker } from "./pages/Checker";
import { CustomerCase } from "./pages/CustomerCase";
import { FileComplaint } from "./pages/FileComplaint";
import { Queue } from "./pages/Queue";

export function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Checker />} />
        <Route path="/demo/complaint" element={<FileComplaint />} />
        <Route path="/demo/complaint/:number" element={<CustomerCase />} />
        <Route path="/demo/queue" element={<Queue />} />
        <Route path="/demo/cases/:number" element={<CasePage />} />
        <Route path="/demo/audit" element={<Audit />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<PageTitle sub="Use the menu to find your way back">Page not found</PageTitle>} />
      </Routes>
    </Layout>
  );
}
