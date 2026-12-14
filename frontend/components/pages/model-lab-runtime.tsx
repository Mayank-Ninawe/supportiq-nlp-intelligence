"use client";

import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { getCapabilities, getModelInfo } from "../../lib/supportiq-api";
import type {
  CapabilitiesResponse,
  ModelInfoResponse,
} from "../../lib/supportiq-api";
import styles from "./model-lab-runtime.module.css";

type RuntimeState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | {
      kind: "ready";
      capabilities: CapabilitiesResponse;
      modelInfo: ModelInfoResponse;
    };

const models = [
  { id: "tfidf", name: "TF-IDF + Logistic Regression" },
  { id: "distilbert", name: "Fine-tuned DistilBERT" },
] as const;

export default function ModelLabRuntime() {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<RuntimeState>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();

    Promise.all([
      getModelInfo(controller.signal),
      getCapabilities(controller.signal),
    ])
      .then(([modelInfo, capabilities]) => {
        if (!controller.signal.aborted) {
          setState({ kind: "ready", modelInfo, capabilities });
        }
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setState({
            kind: "error",
            message:
              error instanceof Error
                ? error.message
                : "The runtime status request failed.",
          });
        }
      });

    return () => controller.abort();
  }, [attempt]);

  return (
    <section className={styles.panel} aria-labelledby="runtime-status-title">
      <div className={styles.panelHeading}>
        <div>
          <span className={styles.eyebrow}>LIVE API / RUNTIME INVENTORY</span>
          <h2 id="runtime-status-title">Provider status</h2>
        </div>
        {state.kind === "ready" ? (
          <span className={styles.globalStatus}>
            Inference: {state.capabilities.inference_status}
          </span>
        ) : null}
      </div>

      {state.kind === "loading" ? (
        <p className={styles.message} role="status" aria-live="polite">
          Checking model-info and capabilities…
        </p>
      ) : null}

      {state.kind === "error" ? (
        <div className={styles.error} role="alert">
          <div>
            <strong>Live runtime status unavailable</strong>
            <p>{state.message}</p>
          </div>
          <button
            type="button"
            onClick={() => {
              setState({ kind: "loading" });
              setAttempt((value) => value + 1);
            }}
          >
            <RefreshCw size={14} aria-hidden="true" />
            Retry status check
          </button>
        </div>
      ) : null}

      {state.kind === "ready" ? (
        <>
          <p className={styles.sourceNote}>
            Provider availability and status come from the API. Version fingerprints and devices appear only when
            returned.
          </p>
          <div className={styles.providerList}>
            {models.map(({ id, name }) => {
              const capabilityProvider = state.capabilities.model_providers.find(
                (provider) => provider.model_id === id,
              );
              const model = state.modelInfo.models.find(
                (provider) => provider.id === id,
              );
              const available = capabilityProvider?.available ?? model?.available;
              const status = capabilityProvider?.status ?? model?.status;
              const version = model?.model_version ?? capabilityProvider?.model_version;
              const device = model?.device ?? capabilityProvider?.device;

              return (
                <article className={styles.provider} key={id}>
                  <div className={styles.providerHeading}>
                    <h3>{name}</h3>
                    <span
                      className={
                        available === true
                          ? styles.available
                          : available === false
                            ? styles.unavailable
                            : styles.notReported
                      }
                    >
                      {available === true
                        ? "Available"
                        : available === false
                          ? "Unavailable"
                          : "Availability not reported"}
                    </span>
                  </div>
                  <dl className={styles.details}>
                    <div>
                      <dt>Provider status</dt>
                      <dd>{status ?? "Not reported"}</dd>
                    </div>
                    {version ? (
                      <div>
                        <dt>Model version fingerprint</dt>
                        <dd className={styles.fingerprint}>{version}</dd>
                      </div>
                    ) : null}
                    {device ? (
                      <div>
                        <dt>Device</dt>
                        <dd>{device.toUpperCase()}</dd>
                      </div>
                    ) : null}
                  </dl>
                </article>
              );
            })}
          </div>
        </>
      ) : null}
    </section>
  );
}
