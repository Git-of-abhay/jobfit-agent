const profileForm = document.querySelector("#profileForm");
const jdForm = document.querySelector("#jdForm");
const setupPanel = document.querySelector("#setupPanel");
const agentPanel = document.querySelector("#agentPanel");
const profileStatus = document.querySelector("#profileStatus");
const resetProfile = document.querySelector("#resetProfile");
const loading = document.querySelector("#loading");
const results = document.querySelector("#results");
const analysisNode = document.querySelector("#analysis");
const searchQueries = document.querySelector("#searchQueries");
const publicContacts = document.querySelector("#publicContacts");
const emailPatterns = document.querySelector("#emailPatterns");
const resumeDraft = document.querySelector("#resumeDraft");
const emailDraft = document.querySelector("#emailDraft");
const downloadPdf = document.querySelector("#downloadPdf");

let currentPack = null;

function profileId() {
  return localStorage.getItem("jobfit.profileId");
}

function setVisible(node, visible) {
  node.classList.toggle("hidden", !visible);
}

async function boot() {
  const id = profileId();
  if (!id) {
    setVisible(setupPanel, true);
    setVisible(agentPanel, false);
    return;
  }
  const response = await fetch(`/api/profile/${id}`);
  if (!response.ok) {
    localStorage.removeItem("jobfit.profileId");
    setVisible(setupPanel, true);
    setVisible(agentPanel, false);
    return;
  }
  const { profile } = await response.json();
  profileStatus.textContent = `Using saved profile for ${profile.name}. Profile ID: ${profile.id}`;
  setVisible(setupPanel, false);
  setVisible(agentPanel, true);
}

profileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(profileForm).entries());
  const response = await fetch("/api/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    alert(data.error || "Could not save profile.");
    return;
  }
  localStorage.setItem("jobfit.profileId", data.profileId);
  profileForm.reset();
  boot();
});

jdForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setVisible(loading, true);
  setVisible(results, false);
  const response = await fetch("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profileId: profileId(), jd: document.querySelector("#jd").value }),
  });
  const data = await response.json();
  setVisible(loading, false);
  if (!response.ok) {
    alert(data.error || "Could not analyze the JD.");
    return;
  }
  currentPack = data;
  renderPack(data);
});

downloadPdf.addEventListener("click", async () => {
  const title = currentPack
    ? `${currentPack.analysis.company} ${currentPack.analysis.role} Resume`
    : "Tailored Resume";
  const response = await fetch("/api/pdf", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, text: resumeDraft.value }),
  });
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "tailored-resume.pdf";
  link.click();
  URL.revokeObjectURL(url);
});

resetProfile.addEventListener("click", () => {
  localStorage.removeItem("jobfit.profileId");
  setVisible(results, false);
  boot();
});

function renderPack(pack) {
  analysisNode.innerHTML = "";
  const rows = [
    ["Company", pack.analysis.company],
    ["Role", pack.analysis.role],
    ["Seniority", pack.analysis.seniority],
    ["Keywords", pack.analysis.keywords.join(", ")],
    ["Summary", pack.analysis.summary],
  ];
  for (const [label, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value || "Not found";
    analysisNode.append(dt, dd);
  }

  searchQueries.innerHTML = "";
  publicContacts.innerHTML = "";
  if (pack.publicContacts && pack.publicContacts.length) {
    for (const contact of pack.publicContacts) {
      const li = document.createElement("li");
      li.textContent = `${contact.name || "Public contact"} - ${contact.email}${contact.position ? ` (${contact.position})` : ""}`;
      publicContacts.append(li);
    }
  } else {
    const li = document.createElement("li");
    li.textContent = "No verified public-contact API results configured. Use the search links below.";
    publicContacts.append(li);
  }
  for (const query of pack.employeeSearch) {
    const li = document.createElement("li");
    const link = document.createElement("a");
    link.href = `https://www.google.com/search?q=${encodeURIComponent(query)}`;
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = query;
    li.append(link);
    searchQueries.append(li);
  }

  emailPatterns.innerHTML = "";
  for (const pattern of pack.emailPatterns) {
    const li = document.createElement("li");
    li.textContent = pattern;
    emailPatterns.append(li);
  }

  resumeDraft.value = pack.resume;
  emailDraft.value = pack.referralEmail;
  setVisible(results, true);
}

boot();
