import { ai } from "hatchable";
export const access = "public";
export const methods = ["POST"];
function parseUrl(input) {
  let u;
  try { u = new URL(input); } catch { throw new Error("Enter a valid GitHub repository URL."); }
  if (u.hostname !== "github.com") throw new Error("Only public github.com repositories are supported.");
  const p = u.pathname.split("/").filter(Boolean);
  if (p.length < 2) throw new Error("Use https://github.com/owner/repo.");
  return {owner:p[0],repo:p[1].replace(".git","")};
}
function githubHeaders() {
  const h = {Accept:"application/vnd.github+json","User-Agent":"CODEFORGE-AI"};
  if (process.env.GITHUB_TOKEN) h.Authorization = "Bearer " + process.env.GITHUB_TOKEN;
  return h;
}
async function getJson(url) {
  const r = await fetch(url,{headers:githubHeaders()});
  if (!r.ok) {
    if (r.status === 403) throw new Error("GitHub API rate limit reached. Add a read-only GITHUB_TOKEN in project Setup, then retry.");
    throw new Error(r.status === 404 ? "Repository not found or not public." : "GitHub API error " + r.status);
  }
  return r.json();
}
export default async function(req,res) {
  try {
    const input = req.body && req.body.repo_url;
    if (typeof input !== "string" || input.length > 300) return res.status(400).json({error:"Provide a public GitHub repository URL."});
    const id = parseUrl(input), base = "https://api.github.com/repos/" + id.owner + "/" + id.repo;
    const meta = await getJson(base);
    if (meta.private || meta.archived) throw new Error("Use an active public repository.");
    const branch = meta.default_branch || "main";
    const commit = await getJson(base + "/commits/" + branch);
    const tree = await getJson(base + "/git/trees/" + commit.sha + "?recursive=1");
    const files = (tree.tree || []).filter(x=>x.type==="blob" && x.path.endsWith(".py") && x.size<18000 && !x.path.includes("site-packages") && !x.path.includes("node_modules")).slice(0,15);
    if (!files.length) throw new Error("No eligible Python files found. This MVP currently supports Python repositories.");
    const source = [];
    for (const f of files) {
      const r = await fetch("https://raw.githubusercontent.com/" + id.owner + "/" + id.repo + "/" + commit.sha + "/" + f.path,{headers:githubHeaders()});
      if (r.ok) source.push({path:f.path,code:(await r.text()).slice(0,9000)});
    }
    const summary = source.map(f=>({path:f.path,functions:[...f.code.matchAll(/def\s+([A-Za-z_]\w*)\s*\(/g)].map(x=>x[1]),classes:[...f.code.matchAll(/class\s+([A-Za-z_]\w*)/g)].map(x=>x[1]),lines:f.code.split("\n").length}));
    const prompt = ["Create one realistic, scoped feature-development coding benchmark task for this actual Python repository.","Return ONLY JSON with keys task_title, problem, requirements array, acceptance_criteria array, implementation_plan array, reference_implementation string, feature_tests string, regression_tests string, risks array.","Ground the task in supplied source. Do not invent APIs. Feature tests cover new behavior; regression tests protect existing behavior. Include pytest drafts where source gives enough context. If not enough context, state assumptions and provide clearly marked TODO drafts. Never claim tests were run.","Repository: "+meta.full_name,"Source commit: "+commit.sha,"File summary: "+JSON.stringify(summary),"Source code: "+JSON.stringify(source)].join("\n\n");
    let task = null, aiStatus = "fallback_scaffold";
    try {
      const out = await ai.generateText({model:"gemini-2.5-flash",prompt,maxSteps:1,purpose:"Generate repository-grounded coding tasks, implementation drafts, feature tests and regression tests."});
      const raw = typeof out === "string" ? out : (out.text || out.output || out.content || "");
      task = JSON.parse(String(raw).trim()); aiStatus = "generated";
    } catch(e) { console.log("AI generation unavailable; using review scaffold",String(e)); }
    if (!task) {
      const target = summary.find(x=>x.functions.length) || summary[0], fn = target.functions.find(x=>!x.startsWith("_")) || target.functions[0] || "main";
      task = {task_title:"Add explicit input validation around "+fn+" in "+target.path,problem:"Review "+target.path+" and define a compatible validation feature around "+fn+". Refine this scaffold against callers and repository conventions before implementation.",requirements:["Document the existing contract and callers of "+fn+".","Specify valid, invalid and boundary input behavior.","Implement predictable errors without breaking valid calls."],acceptance_criteria:["Existing valid behavior remains compatible.","Invalid inputs produce documented errors.","Boundary cases are covered by focused pytest tests.","Existing regression tests continue to pass."],implementation_plan:["Inspect the pinned source and callers.","Agree on input contract and error behavior.","Implement the smallest compatible change.","Add feature and regression tests, then run the full suite."],reference_implementation:"# REVIEW REQUIRED: confirm function signature and contract before implementing.",feature_tests:"# TODO: add pytest cases for valid, invalid and boundary inputs.",regression_tests:"# Run existing tests and add assertions for existing callers.",risks:["The snapshot may not expose all call sites.","Drafts are not executed or correctness-certified."]};
    }
    return res.json({repository:{full_name:meta.full_name,html_url:meta.html_url,default_branch:branch,commit_sha:commit.sha,commit_url:commit.html_url,language:meta.language},analysis:{python_files_scanned:source.length,files:summary,total_functions:summary.reduce((n,x)=>n+x.functions.length,0),total_classes:summary.reduce((n,x)=>n+x.classes.length,0)},task,provenance:{generator:"CODEFORGE AI",ai_status:aiStatus,source_commit:commit.sha,generated_at:new Date().toISOString(),review_status:"human_review_required",execution_status:"not_executed"}});
  } catch(e) { return res.status(400).json({error:e.message || "Analysis failed."}); }
}