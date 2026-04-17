import { useMemo, useState } from "react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8090";

const INITIAL_WORKFLOW_STATE = {
  session_id: null,
  classify_result: null,
  split_result: null,
  extraction_result: null,
  consistency_result: null,
  province_detection_result: null,
  rules_validation_result: null
};

const sections = [
  { key: "stream", label: "Pipeline Stream" },
  { key: "allFlags", label: "All Findings" },
  { key: "classification", label: "Classification Result" },
  { key: "split", label: "Split Result" },
  { key: "extraction", label: "Extraction Result" },
  { key: "address", label: "Address Flags" },
  { key: "vehicle", label: "Vehicle Flags" },
  { key: "fi", label: "F&I Alignment Flags" },
  { key: "signature", label: "Signature Flags" },
  { key: "autoRules", label: "Automotive Rules Flags" },
  { key: "provRules", label: "Provincial Rules Flags" },
  { key: "fedRules", label: "Federal Rules Flags" },
  { key: "provinceDetect", label: "Province Detection" }
];

function pretty(value) {
  return JSON.stringify(value ?? {}, null, 2);
}

function isObject(value) {
  return !!value && typeof value === "object" && !Array.isArray(value);
}

function isWorkflowStateLike(payload) {
  if (!isObject(payload)) {
    return false;
  }

  const keys = [
    "session_id",
    "classify_result",
    "split_result",
    "extraction_result",
    "consistency_result",
    "province_detection_result",
    "rules_validation_result"
  ];

  return keys.some((key) => key in payload);
}

function mergeWorkflowState(prevState, incoming) {
  if (!isObject(incoming)) {
    return prevState;
  }

  const nextState = { ...prevState };
  const keys = [
    "classify_result",
    "split_result",
    "extraction_result",
    "consistency_result",
    "province_detection_result",
    "rules_validation_result"
  ];

  if (incoming.session_id) {
    nextState.session_id = incoming.session_id;
  }

  for (const key of keys) {
    if (incoming[key] !== undefined && incoming[key] !== null) {
      nextState[key] = incoming[key];
    }
  }

  return nextState;
}

function extractStateFromEventPayload(payload) {
  if (!isObject(payload)) {
    return null;
  }

  const candidates = [
    payload,
    payload.data,
    payload.result,
    payload.output,
    payload.data?.result,
    payload.data?.output,
    payload.data?.state,
    payload.state
  ];

  for (const candidate of candidates) {
    if (candidate && typeof candidate === "object" && isWorkflowStateLike(candidate)) {
      return candidate;
    }
  }

  return null;
}

function createReprParser(text) {
  let i = 0;

  const skipWhitespace = () => {
    while (i < text.length && /\s/.test(text[i])) i += 1;
  };

  const peek = () => text[i];

  const parseIdentifier = () => {
    const start = i;
    while (i < text.length && /[A-Za-z0-9_]/.test(text[i])) i += 1;
    return text.slice(start, i);
  };

  const parseString = () => {
    const quote = text[i];
    i += 1;
    let out = "";
    while (i < text.length) {
      const ch = text[i];
      if (ch === "\\") {
        const next = text[i + 1];
        if (next === "n") {
          out += "\n";
          i += 2;
          continue;
        }
        if (next === "t") {
          out += "\t";
          i += 2;
          continue;
        }
        if (next === "r") {
          out += "\r";
          i += 2;
          continue;
        }
        if (next === "\\" || next === "'" || next === '"') {
          out += next;
          i += 2;
          continue;
        }
      }
      if (ch === quote) {
        i += 1;
        return out;
      }
      out += ch;
      i += 1;
    }
    return out;
  };

  const parseNumber = () => {
    const start = i;
    if (text[i] === "-") i += 1;
    while (i < text.length && /[0-9]/.test(text[i])) i += 1;
    if (text[i] === ".") {
      i += 1;
      while (i < text.length && /[0-9]/.test(text[i])) i += 1;
    }
    const raw = text.slice(start, i);
    return Number(raw);
  };

  const parseList = () => {
    const list = [];
    i += 1;
    skipWhitespace();
    while (i < text.length && peek() !== "]") {
      list.push(parseValue());
      skipWhitespace();
      if (peek() === ",") {
        i += 1;
        skipWhitespace();
      }
    }
    if (peek() === "]") i += 1;
    return list;
  };

  const parseDict = () => {
    const obj = {};
    i += 1;
    skipWhitespace();

    while (i < text.length && peek() !== "}") {
      const key = parseValue();
      skipWhitespace();
      if (peek() !== ":") {
        throw new Error("Invalid dict payload");
      }
      i += 1;
      skipWhitespace();
      const value = parseValue();
      obj[String(key)] = value;
      skipWhitespace();
      if (peek() === ",") {
        i += 1;
        skipWhitespace();
      }
    }

    if (peek() === "}") i += 1;
    return obj;
  };

  const parseModelCall = (name) => {
    const obj = { _type: name };
    const args = [];
    i += 1;
    skipWhitespace();

    while (i < text.length && peek() !== ")") {
      const before = i;
      const key = parseIdentifier();
      skipWhitespace();

      if (key && peek() === "=") {
        i += 1;
        skipWhitespace();
        obj[key] = parseValue();
      } else {
        i = before;
        args.push(parseValue());
      }

      skipWhitespace();
      if (peek() === ",") {
        i += 1;
        skipWhitespace();
      }
    }

    if (peek() === ")") i += 1;
    if (args.length) obj._args = args;
    return obj;
  };

  const parseValue = () => {
    skipWhitespace();
    const ch = peek();

    if (ch === "'" || ch === '"') return parseString();
    if (ch === "[") return parseList();
    if (ch === "{") return parseDict();
    if (ch === "-" || /[0-9]/.test(ch)) return parseNumber();

    const ident = parseIdentifier();
    if (!ident) {
      throw new Error("Invalid repr payload");
    }

    skipWhitespace();
    if (ident === "None") return null;
    if (ident === "True") return true;
    if (ident === "False") return false;
    if (peek() === "(") return parseModelCall(ident);
    return ident;
  };

  return {
    parse() {
      return parseValue();
    }
  };
}

function parseWorkflowEventText(raw) {
  if (!raw || !raw.startsWith("WorkflowEvent(")) {
    return { kind: "text", raw: raw || "" };
  }

  try {
    const parsed = createReprParser(raw).parse();
    if (!isObject(parsed) || parsed._type !== "WorkflowEvent") {
      return { kind: "text", raw };
    }

    return {
      kind: "workflow",
      type: parsed.type || "unknown",
      executorId: parsed.executor_id || null,
      iteration: typeof parsed.iteration === "number" ? parsed.iteration : null,
      data: parsed.data,
      raw
    };
  } catch {
    return { kind: "text", raw };
  }
}

function buildStateUpdateFromEvent(event) {
  if (!event || event.kind !== "workflow") {
    return null;
  }

  const maybeState = extractStateFromEventPayload(event.data);
  if (maybeState) {
    return maybeState;
  }

  if (event.type !== "output") {
    return null;
  }

  const executorId = event.executorId;
  const data = event.data;

  if (!executorId || !isObject(data)) {
    return null;
  }

  if (executorId === "classify_agent") return { classify_result: data };
  if (executorId === "split_agent") return { split_result: data };
  if (executorId === "extraction_agent") return { extraction_result: data };
  if (executorId === "consistency_aggregator") return { consistency_result: data };
  if (executorId === "province_detection_agent") return { province_detection_result: data };
  if (executorId === "rules_validation_aggregator") return { rules_validation_result: data };

  return null;
}

function StreamDashboard({ events, loading }) {
  const parsed = events.map(parseWorkflowEventText);
  const workflowEvents = parsed.filter((event) => event.kind === "workflow");

  const timeline = workflowEvents.map((event, index) => {
    const parts = [event.type];
    if (event.executorId) parts.push(event.executorId);
    if (event.iteration !== null) parts.push(`iteration ${event.iteration}`);
    return {
      id: `${event.type}-${event.executorId || "none"}-${index}`,
      label: parts.join(" | ")
    };
  });

  return (
    <section className="card">
      <h3>Pipeline Stream</h3>

      {!events.length && !loading && <p className="empty-state">Run the pipeline to see streamed events.</p>}
      {!events.length && loading && (
        <div className="loading-inline">
          <span className="spinner" aria-hidden="true" />
          <p className="empty-state">Waiting for stream events...</p>
        </div>
      )}

      {!!events.length && (
        <div className="stack">
          <div>
            <h4>Timeline</h4>
            <ul className="plain-list">
              {timeline.map((item) => (
                <li key={item.id}>{item.label}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </section>
  );
}

function renderFlagsDomain(domainData, activeDocIndex, onSelectDoc, onFlagClick) {
  if (!domainData) {
    return <p className="empty-state">No data available yet.</p>;
  }

  const documents = domainData.documents ?? [];
  if (!documents.length) {
    return <p className="empty-state">No flags raised for this check.</p>;
  }

  const safeIndex = Math.min(activeDocIndex, documents.length - 1);
  const selectedDoc = documents[safeIndex];

  return (
    <section className="card">
      <div className="subtabs">
        {documents.map((doc, index) => (
          <button
            className={index === safeIndex ? "subtab active" : "subtab"}
            key={`${doc.type}-${doc.pages}-${index}`}
            onClick={() => onSelectDoc(index)}
            type="button"
          >
            {doc.type}
          </button>
        ))}
      </div>

      <header className="card-header">
        <h4>{selectedDoc.type}</h4>
        <span>{selectedDoc.pages}</span>
      </header>

      <ul className="flags-list">
        {(selectedDoc.flags ?? []).map((flag, flagIndex) => (
          <li
            className={`flag-row ${flag.status || "review"} clickable-flag`}
            key={`${flag.check_type}-${flagIndex}`}
            onClick={() =>
              onFlagClick({
                splitDocumentUrl: selectedDoc.split_document_url,
                comment: flag.comment,
                checkType: flag.check_type,
                documentType: selectedDoc.type,
                status: flag.status || "review",
              })
            }
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onFlagClick({
                  splitDocumentUrl: selectedDoc.split_document_url,
                  comment: flag.comment,
                  checkType: flag.check_type,
                  documentType: selectedDoc.type,
                  status: flag.status || "review",
                });
              }
            }}
          >
            <div className="flag-meta">
              <strong>{flag.check_type}</strong>
              <span>{flag.status}</span>
            </div>
            <p>{flag.comment}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

function getStatusIcon(status) {
  if (status === "pass") return "✓";
  if (status === "fail") return "!";
  return "?";
}

function buildGroupedFindings(workflowState) {
  const consistencySections = [
    {
      title: "Address Consistency",
      data: workflowState?.consistency_result?.address_check,
    },
    {
      title: "Vehicle Consistency",
      data: workflowState?.consistency_result?.vehicle_check,
    },
    {
      title: "F&I Alignment",
      data: workflowState?.consistency_result?.fi_alignment_check,
    },
    {
      title: "Signature Presence",
      data: workflowState?.consistency_result?.signature_presence_check,
    },
  ];

  const ruleSections = [
    {
      title: "Automotive Rules",
      data: workflowState?.rules_validation_result?.automotive_rules_check,
    },
    {
      title: "Provincial Rules",
      data: workflowState?.rules_validation_result?.provincial_rules_check,
    },
    {
      title: "Federal Rules",
      data: workflowState?.rules_validation_result?.federal_rules_check,
    },
  ];

  const normalizeSection = (section) => ({
    title: section.title,
    items: (section.data?.documents ?? []).flatMap((doc) =>
      (doc.flags ?? []).map((flag, index) => ({
        id: `${section.title}-${doc.type}-${flag.check_type}-${index}`,
        documentType: doc.type,
        splitDocumentUrl: doc.split_document_url,
        checkType: flag.check_type,
        comment: flag.comment,
        status: flag.status || "review",
      }))
    ),
  });

  return {
    consistency: consistencySections.map(normalizeSection),
    rules: ruleSections.map(normalizeSection),
  };
}

function AllFindingsView({ workflowState, onItemClick }) {
  const grouped = buildGroupedFindings(workflowState);
  const hasAnyFindings = [...grouped.consistency, ...grouped.rules].some(
    (section) => section.items.length > 0
  );

  if (!hasAnyFindings) {
    return (
      <section className="card">
        <div className="loading-inline">
          <span className="spinner" aria-hidden="true" />
          <p className="empty-state">Waiting for findings and passes...</p>
        </div>
      </section>
    );
  }

  const renderSectionGroup = (groupTitle, sections) => (
    <section className="card findings-card">
      <h3>{groupTitle}</h3>
      <div className="stack">
        {sections.map((section) => (
          <div className="finding-section" key={section.title}>
            <h4>{section.title}</h4>
            {!section.items.length && <p className="empty-state">No items yet.</p>}
            {!!section.items.length && (
              <ul className="findings-list">
                {section.items.map((item) => (
                  <li
                    className={`finding-item ${item.status}`}
                    key={item.id}
                    onClick={() => onItemClick(item)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onItemClick(item);
                      }
                    }}
                  >
                    <div className="finding-status" aria-hidden="true">
                      {getStatusIcon(item.status)}
                    </div>
                    <div className="finding-body">
                      <div className="finding-topline">
                        <strong>{item.checkType}</strong>
                        <span className="finding-document">{item.documentType}</span>
                        <span className={`finding-badge ${item.status}`}>{item.status}</span>
                      </div>
                      <p>{item.comment}</p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </section>
  );

  return (
    <div className="stack">
      {renderSectionGroup("Consistency Checks", grouped.consistency)}
      {renderSectionGroup("Rules Validation", grouped.rules)}
    </div>
  );
}

export default function App() {
  const [url, setUrl] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [uploadFile, setUploadFile] = useState(null);
  const [activeSection, setActiveSection] = useState("stream");
  const [activeExtractionDoc, setActiveExtractionDoc] = useState(0);
  const [activeFlagsDoc, setActiveFlagsDoc] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [workflowState, setWorkflowState] = useState(INITIAL_WORKFLOW_STATE);
  const [streamEvents, setStreamEvents] = useState([]);
  const [sasCache, setSasCache] = useState({});
  const [reviewModal, setReviewModal] = useState({
    open: false,
    loading: false,
    error: "",
    sasUrl: "",
    comment: "",
    checkType: "",
    documentType: "",
    status: "review",
  });

  const classificationDocs = useMemo(
    () => workflowState?.classify_result?.documents ?? [],
    [workflowState]
  );
  const splitDocs = useMemo(
    () => workflowState?.split_result?.documents ?? [],
    [workflowState]
  );
  const extractionDocs = useMemo(
    () => workflowState?.extraction_result?.extracted_documents ?? [],
    [workflowState]
  );

  const progressPercent = useMemo(() => {
    const completed =
      (workflowState.classify_result ? 1 : 0) +
      (workflowState.split_result ? 1 : 0) +
      (workflowState.extraction_result ? 1 : 0) +
      (workflowState.consistency_result?.address_check ? 1 : 0) +
      (workflowState.consistency_result?.vehicle_check ? 1 : 0) +
      (workflowState.consistency_result?.fi_alignment_check ? 1 : 0) +
      (workflowState.consistency_result?.signature_presence_check ? 1 : 0) +
      (workflowState.province_detection_result ? 1 : 0) +
      (workflowState.rules_validation_result?.automotive_rules_check ? 1 : 0) +
      (workflowState.rules_validation_result?.provincial_rules_check ? 1 : 0) +
      (workflowState.rules_validation_result?.federal_rules_check ? 1 : 0);

    const total = 11;
    if (!loading && completed === 0) {
      return 0;
    }
    if (!loading && completed === total) {
      return 100;
    }
    return Math.max(3, Math.round((completed / total) * 100));
  }, [workflowState, loading]);

  const showProgress = loading || progressPercent > 0;

  function renderWaiting(message) {
    return (
      <section className="card">
        <div className="loading-inline">
          <span className="spinner" aria-hidden="true" />
          <p className="empty-state">{message}</p>
        </div>
      </section>
    );
  }

  function generateSessionId() {
    if (typeof crypto !== "undefined" && crypto.randomUUID) {
      return `session-${crypto.randomUUID().slice(0, 12)}`;
    }
    return `session-${Date.now()}`;
  }

  async function uploadDealJacket(file) {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(`${API_BASE_URL}/process/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const bodyText = await response.text();
      throw new Error(`Upload failed (${response.status}): ${bodyText}`);
    }

    return response.json();
  }

  async function runPipeline() {
    if (!url.trim() && !uploadFile) {
      setError("Provide a PDF URL or upload a PDF file.");
      return;
    }

    setLoading(true);
    setError("");
    setStreamEvents([]);
    setActiveSection("stream");
    setActiveExtractionDoc(0);
    setActiveFlagsDoc({});

    try {
      let pipelineUrl = url.trim();
      let nextSessionId = sessionId.trim();

      if (uploadFile) {
        const uploadResult = await uploadDealJacket(uploadFile);
        pipelineUrl = uploadResult.url;
        nextSessionId = uploadResult.session_id;
        setUrl(uploadResult.url);
        setSessionId(uploadResult.session_id);
        setUploadFile(null);
      } else if (!nextSessionId) {
        nextSessionId = generateSessionId();
        setSessionId(nextSessionId);
      }

      setWorkflowState({ ...INITIAL_WORKFLOW_STATE, session_id: nextSessionId });

      const response = await fetch(`${API_BASE_URL}/process/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream"
        },
        body: JSON.stringify({
          url: pipelineUrl,
          session_id: nextSessionId
        })
      });

      if (!response.ok) {
        const bodyText = await response.text();
        throw new Error(`Pipeline failed (${response.status}): ${bodyText}`);
      }

      if (!response.body) {
        throw new Error("Pipeline stream is not available from server response.");
      }

      const decoder = new TextDecoder();
      const reader = response.body.getReader();
      let buffer = "";

      const processChunk = (chunk) => {
        const lines = chunk.split("\n");
        const dataLines = lines
          .filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).trim())
          .filter(Boolean);

        if (!dataLines.length) {
          return;
        }

        const dataText = dataLines.join("\n");
        setStreamEvents((prev) => [...prev, dataText]);

        const event = parseWorkflowEventText(dataText);
        const stateUpdate = buildStateUpdateFromEvent(event);
        if (stateUpdate) {
          setWorkflowState((prev) => mergeWorkflowState(prev, stateUpdate));
        }
      };

      while (true) {
        const { value, done } = await reader.read();
        if (done) {
          break;
        }

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        events.forEach(processChunk);
      }

      if (buffer.trim()) {
        processChunk(buffer);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  async function fetchSasUrl(splitUrl) {
    if (!splitUrl) {
      throw new Error("Split document URL is not available for this finding.");
    }

    if (sasCache[splitUrl]) {
      return sasCache[splitUrl];
    }

    const response = await fetch(
      `${API_BASE_URL}/blob/sas-token?url=${encodeURIComponent(splitUrl)}`
    );
    if (!response.ok) {
      const bodyText = await response.text();
      throw new Error(`Failed to fetch SAS token (${response.status}): ${bodyText}`);
    }

    const payload = await response.json();
    const sasUrl = payload.sas_url;
    setSasCache((prev) => ({ ...prev, [splitUrl]: sasUrl }));
    return sasUrl;
  }

  async function openReviewModal(item) {
    setReviewModal({
      open: true,
      loading: true,
      error: "",
      sasUrl: "",
      comment: item.comment || "",
      checkType: item.checkType || "",
      documentType: item.documentType || "",
      status: item.status || "review",
    });

    try {
      const sasUrl = await fetchSasUrl(item.splitDocumentUrl);
      setReviewModal((prev) => ({ ...prev, loading: false, sasUrl }));
    } catch (err) {
      setReviewModal((prev) => ({
        ...prev,
        loading: false,
        error: err instanceof Error ? err.message : String(err),
      }));
    }
  }

  function closeReviewModal() {
    setReviewModal((prev) => ({ ...prev, open: false }));
  }

  function renderMainContent() {
    if (activeSection === "stream") {
      return <StreamDashboard events={streamEvents} loading={loading} />;
    }

    if (activeSection === "allFlags") {
      return <AllFindingsView workflowState={workflowState} onItemClick={openReviewModal} />;
    }

    if (activeSection === "classification") {
      if (!classificationDocs.length) {
        return renderWaiting("Waiting for classification result...");
      }
      return (
        <section className="card">
          <h3>Classification Result</h3>
          <pre>{pretty(classificationDocs)}</pre>
        </section>
      );
    }

    if (activeSection === "split") {
      if (!splitDocs.length) {
        return renderWaiting("Waiting for split result...");
      }
      return (
        <section className="card">
          <h3>Split Result</h3>
          <pre>{pretty(splitDocs)}</pre>
        </section>
      );
    }

    if (activeSection === "extraction") {
      if (!extractionDocs.length) {
        return renderWaiting("Waiting for extraction result...");
      }
      return (
        <section className="card">
          <h3>Extraction Result</h3>
          <div className="subtabs">
            {extractionDocs.map((doc, index) => (
              <button
                className={index === activeExtractionDoc ? "subtab active" : "subtab"}
                key={`${doc.type}-${doc.pages}-${index}`}
                onClick={() => setActiveExtractionDoc(index)}
                type="button"
              >
                {doc.type}
              </button>
            ))}
          </div>
          <pre>{pretty(extractionDocs[activeExtractionDoc])}</pre>
        </section>
      );
    }

    if (activeSection === "address") {
      if (!workflowState?.consistency_result?.address_check) {
        return renderWaiting("Waiting for address consistency flags...");
      }
      return renderFlagsDomain(
        workflowState?.consistency_result?.address_check,
        activeFlagsDoc.address ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, address: index })),
        openReviewModal
      );
    }

    if (activeSection === "vehicle") {
      if (!workflowState?.consistency_result?.vehicle_check) {
        return renderWaiting("Waiting for vehicle consistency flags...");
      }
      return renderFlagsDomain(
        workflowState?.consistency_result?.vehicle_check,
        activeFlagsDoc.vehicle ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, vehicle: index })),
        openReviewModal
      );
    }

    if (activeSection === "fi") {
      if (!workflowState?.consistency_result?.fi_alignment_check) {
        return renderWaiting("Waiting for F&I alignment flags...");
      }
      return renderFlagsDomain(
        workflowState?.consistency_result?.fi_alignment_check,
        activeFlagsDoc.fi ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, fi: index })),
        openReviewModal
      );
    }

    if (activeSection === "signature") {
      if (!workflowState?.consistency_result?.signature_presence_check) {
        return renderWaiting("Waiting for signature flags...");
      }
      return renderFlagsDomain(
        workflowState?.consistency_result?.signature_presence_check,
        activeFlagsDoc.signature ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, signature: index })),
        openReviewModal
      );
    }

    if (activeSection === "autoRules") {
      if (!workflowState?.rules_validation_result?.automotive_rules_check) {
        return renderWaiting("Waiting for automotive rules flags...");
      }
      return renderFlagsDomain(
        workflowState?.rules_validation_result?.automotive_rules_check,
        activeFlagsDoc.autoRules ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, autoRules: index })),
        openReviewModal
      );
    }

    if (activeSection === "provRules") {
      if (!workflowState?.rules_validation_result?.provincial_rules_check) {
        return renderWaiting("Waiting for provincial rules flags...");
      }
      return renderFlagsDomain(
        workflowState?.rules_validation_result?.provincial_rules_check,
        activeFlagsDoc.provRules ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, provRules: index })),
        openReviewModal
      );
    }

    if (activeSection === "fedRules") {
      if (!workflowState?.rules_validation_result?.federal_rules_check) {
        return renderWaiting("Waiting for federal rules flags...");
      }
      return renderFlagsDomain(
        workflowState?.rules_validation_result?.federal_rules_check,
        activeFlagsDoc.fedRules ?? 0,
        (index) => setActiveFlagsDoc((prev) => ({ ...prev, fedRules: index })),
        openReviewModal
      );
    }

    if (activeSection === "provinceDetect") {
      if (!workflowState?.province_detection_result) {
        return renderWaiting("Waiting for province detection result...");
      }
      return (
        <section className="card">
          <h3>Province Detection</h3>
          <pre>{pretty(workflowState?.province_detection_result)}</pre>
        </section>
      );
    }

    return <p className="empty-state">Select a section.</p>;
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <h1>Deal Jacket Review Hub</h1>
        <p>Evaluate document packages, inspect extracted data, and review compliance findings in one place.</p>
        {showProgress && (
          <div className="progress-wrap" role="status" aria-live="polite">
            <div className="progress-label-row">
              <span>{loading ? "Pipeline in progress" : "Pipeline complete"}</span>
              <span>{progressPercent}%</span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${progressPercent}%` }} />
            </div>
          </div>
        )}
      </header>

      <section className="run-panel card">
        <div className="field-grid">
          <label>
            PDF URL
            <input
              placeholder="https://.../document.pdf"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
          </label>
          <label>
            Upload PDF
            <input
              accept="application/pdf"
              onChange={(e) => setUploadFile(e.target.files?.[0] ?? null)}
              type="file"
            />
          </label>
          <label>
            Session ID
            <input
              placeholder="Generated automatically"
              readOnly
              value={sessionId}
            />
          </label>
        </div>

        <button className="run-btn" onClick={runPipeline} disabled={loading} type="button">
          {loading ? (
            <span className="btn-content">
              <span className="spinner spinner-light" aria-hidden="true" />
              Running Pipeline...
            </span>
          ) : (
            "Run Pipeline"
          )}
        </button>

        {error && <p className="error">{error}</p>}
      </section>

      <div className="layout">
        <aside className="sidebar card">
          <h3>Results</h3>
          <nav>
            {sections.map((section) => (
              <button
                className={activeSection === section.key ? "side-tab active" : "side-tab"}
                key={section.key}
                onClick={() => setActiveSection(section.key)}
                type="button"
              >
                {section.label}
              </button>
            ))}
          </nav>
        </aside>

        <main className="main-content">
          {renderMainContent()}
        </main>
      </div>

      {reviewModal.open && (
        <div className="modal-backdrop" onClick={closeReviewModal} role="presentation">
          <div className="modal-card" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="modal-header">
              <h3>Manual Review</h3>
              <button className="close-btn" onClick={closeReviewModal} type="button">
                Close
              </button>
            </div>

            <div className="modal-meta">
              <span><strong>Document:</strong> {reviewModal.documentType}</span>
              <span><strong>Check:</strong> {reviewModal.checkType}</span>
              <span className={`finding-badge ${reviewModal.status}`}>{reviewModal.status}</span>
            </div>

            <div className="modal-comment">
              <strong>Agent Comment</strong>
              <p>{reviewModal.comment || "No comment provided."}</p>
            </div>

            <div className="pdf-viewer-wrap">
              {reviewModal.loading && (
                <div className="loading-inline">
                  <span className="spinner" aria-hidden="true" />
                  <p className="empty-state">Fetching secure document link...</p>
                </div>
              )}
              {!reviewModal.loading && !!reviewModal.error && (
                <p className="error">{reviewModal.error}</p>
              )}
              {!reviewModal.loading && !reviewModal.error && !!reviewModal.sasUrl && (
                <iframe className="pdf-frame" src={reviewModal.sasUrl} title="Split document review" />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
