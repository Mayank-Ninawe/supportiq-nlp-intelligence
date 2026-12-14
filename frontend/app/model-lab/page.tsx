import type { Metadata } from "next";
import WorkspaceLayout from "../../components/navigation/workspace-layout";
import { ModelLaboratoryPage } from "../../components/pages/workspace-pages";

export const metadata: Metadata = {
  title: "Model laboratory",
  description: "Inspect SupportIQ model configurations and live runtime status.",
};

export default function ModelLabRoute() {
  return (
    <WorkspaceLayout activePath="/model-lab" section="INSIGHTS" title="Model laboratory">
      <ModelLaboratoryPage />
    </WorkspaceLayout>
  );
}
