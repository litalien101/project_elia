"""Authenticated HTTP boundary for ELIA's graph, avatar, and local chat UI."""
import json, os, time, sqlite3, hashlib, urllib.parse, urllib.request, hmac, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from elia.avatar_intent import compile_intent
from elia.proof_check import check_reasoning_trace
from elia.affect import initial_affect_state
from elia.cognitive_loop import CognitiveLoop
from elia.c3cloud_agent import C3CloudRequestError, complete_request, model_catalog
HOST=os.environ.get("ELIA_WEB_HOST","127.0.0.1")
PORT=int(os.environ.get("ELIA_WEB_PORT","8787"))
TOKEN=os.environ.get("ELIA_WEB_TOKEN","")
MAX_BODY=32*1024
MAX_AGENT_BODY=128*1024
MAX_CHAT_INPUT=4000
MAX_CHAT_MESSAGES=12
MAX_CHAT_CHARS=24000
SESSION_TTL=12*60*60
SESSIONS={}
SESSION_LOCK=threading.Lock()
CHAT_COGNITIVE_LOOP=CognitiveLoop()
AGENT_AFFECT=initial_affect_state()
AGENT_AFFECT_REVISION=0
AGENT_AFFECT_LOCK=threading.Lock()
ROOT=Path(__file__).parent
FILES={"/":"landing.html","/landing.css":"landing.css","/chat.js":"chat.js","/avatar.js":"avatar.js","/assets/woman_base.obj":"assets/woman_base.obj","/vendor/three.min.js":"vendor/three.min.js","/assets/elia/elia_face_rig.glb":"assets/elia/elia_face_rig.glb","/face.js":"face.js","/vendor/three.module.js":"vendor/three.module.js","/vendor/GLTFLoader.js":"vendor/GLTFLoader.js","/vendor/BufferGeometryUtils.js":"vendor/BufferGeometryUtils.js"}

PRESENCE_NODES=[
 {"id":"attention","kind":"attention","anchor":"head","display":"attention","status":"active","confidence":0.82},
 {"id":"observation","kind":"observation","anchor":"eyes","display":"observation","status":"active","confidence":0.74},
 {"id":"goal","kind":"goal","anchor":"chest","display":"goal","status":"active","confidence":0.9},
 {"id":"evidence","kind":"evidence","anchor":"torso","display":"evidence","status":"supporting","confidence":0.86},
 {"id":"safety","kind":"constraint","anchor":"spine","display":"safety boundary","status":"guarded","confidence":0.97},
 {"id":"action","kind":"action","anchor":"hands","display":"action boundary","status":"ready","confidence":0.78},
 {"id":"inference","kind":"inference","anchor":"halo","display":"inference path","status":"active","confidence":0.7}
]
THINKING_NODES=[
 {"id":"thinking-core","kind":"system","region":"head","label":"Thinking core","status":"active","confidence":0.93,"energy":0.82,"artifact":None},
 {"id":"attention","kind":"attention","region":"head","label":"Attention","status":"active","confidence":0.86,"energy":0.78,"artifact":None},
 {"id":"question","kind":"question","region":"head","label":"Active question","status":"active","confidence":0.91,"energy":0.88,"artifact":{"id":"artifact-question","kind":"visualization","title":"Question state","url":"/v1/thinking/artifacts/artifact-question"}},
 {"id":"memory","kind":"memory","region":"head","label":"User-approved memory","status":"retrieved","confidence":0.84,"energy":0.62,"artifact":{"id":"artifact-memory","kind":"evidence","title":"Source memory","url":"/v1/thinking/artifacts/artifact-memory"}},
 {"id":"evidence","kind":"evidence","region":"head","label":"Evidence bundle","status":"supporting","confidence":0.79,"energy":0.71,"artifact":{"id":"artifact-evidence","kind":"visualization","title":"Evidence map","url":"/v1/thinking/artifacts/artifact-evidence"}},
 {"id":"hypothesis","kind":"hypothesis","region":"head","label":"Working hypothesis","status":"provisional","confidence":0.68,"energy":0.59,"artifact":{"id":"artifact-hypothesis","kind":"visualization","title":"Hypothesis evolution","url":"/v1/thinking/artifacts/artifact-hypothesis"}},
 {"id":"decision","kind":"decision","region":"head","label":"Proposed next step","status":"awaiting_approval","confidence":0.74,"energy":0.55,"artifact":{"id":"artifact-decision","kind":"visualization","title":"Decision proposal","url":"/v1/thinking/artifacts/artifact-decision"}},
 {"id":"safety","kind":"constraint","region":"head","label":"Safety boundary","status":"guarded","confidence":0.98,"energy":0.9,"artifact":None}
]
THINKING_EDGES=[
 {"id":"attention-question","from":"attention","to":"question","kind":"focuses","weight":0.91},
 {"id":"question-memory","from":"question","to":"memory","kind":"retrieves","weight":0.62},
 {"id":"memory-evidence","from":"memory","to":"evidence","kind":"supports","weight":0.84},
 {"id":"question-evidence","from":"question","to":"evidence","kind":"requests","weight":0.79},
 {"id":"evidence-hypothesis","from":"evidence","to":"hypothesis","kind":"informs","weight":0.75},
 {"id":"hypothesis-decision","from":"hypothesis","to":"decision","kind":"proposes","weight":0.67},
 {"id":"safety-decision","from":"safety","to":"decision","kind":"constrains","weight":0.98},
 {"id":"thinking-core-attention","from":"thinking-core","to":"attention","kind":"routes","weight":0.88}
]
def seed_proposal():
 return {"schema":"SeedProposal.v1","proposalId":"proposal-demo-reasoning-001","status":"consumed","approvedBy":"owner","approvalScope":"one synthetic proposal-only reasoning run","facts":["kind(wave_gesture,avatar_intent)","status(wave_gesture,proposal)"],"rule":"kind(X,avatar_intent) & status(X,proposal) -> may_present_proposal(X)","query":"may_present_proposal(wave_gesture)","runId":"d65435dc-7b6e-4755-8211-0a4d7306f77f","singleUse":True,"externalEffects":False,"writesToMemory":False}

def reasoning_trace(query):
 started=int(time.time()*1000)
 if not isinstance(query,str) or not query or len(query)>300:
  return {"schema":"ReasoningTrace.v1","status":"invalid_query","reason":"query_must_be_1_to_300_characters","redaction":"structural_only","startedAt":started}
 query_hash=hashlib.sha256(query.encode()).hexdigest()
 try:
  db=sqlite3.connect("file:/srv/elia_ai/data/reasoning.sqlite3?mode=ro",uri=True,timeout=1)
  row=db.execute("SELECT payload_json,payload_sha256 FROM reasoning_trace_artifacts WHERE query_hash=?",(query_hash,)).fetchone()
  db.close()
  if not row:
   return {"schema":"ReasoningTrace.v1","status":"unavailable","reason":"no_recorded_run_for_query","queryHash":query_hash,"redaction":"structural_only","startedAt":started}
  payload=row[0]
  if hashlib.sha256(payload.encode()).hexdigest()!=row[1]:
   return {"schema":"ReasoningTrace.v1","status":"trace_integrity_failed","queryHash":query_hash,"redaction":"structural_only","startedAt":started}
  result=json.loads(payload)
  result.update({"title":"Proposal can be shown as a proposal","summary":"Recorded proof from ELIA’s bounded rule engine using owner-approved synthetic facts. It demonstrates a rule derivation only; it does not prove safety enforcement or execute an action.","frames":[{"at":0,"label":"2 approved facts","intensity":.45},{"at":1,"label":"1 rule applied","intensity":.72},{"at":2,"label":"proposal may be presented","intensity":.9}]})
  return result
 except (OSError,sqlite3.Error,ValueError):
  return {"schema":"ReasoningTrace.v1","status":"unavailable","reason":"recorded_trace_store_unavailable","queryHash":query_hash,"redaction":"structural_only","startedAt":started}

def runtime_projection():
 memory_count=0; source_count=0; fact_count=0; rule_count=0; trace_count=0
 try:
  db=sqlite3.connect("/srv/elia_ai/data/elia.sqlite3",timeout=1)
  memory_count=int(db.execute("SELECT count(*) FROM memories").fetchone()[0])
  source_count=int(db.execute("SELECT count(*) FROM source_events").fetchone()[0])
  db.close()
 except (OSError, sqlite3.Error):
  pass
 reasoning_path="/srv/elia_ai/data/reasoning.sqlite3"
 if os.path.isfile(reasoning_path):
  try:
   rdb=sqlite3.connect(reasoning_path,timeout=1)
   fact_count=int(rdb.execute("SELECT count(*) FROM facts").fetchone()[0]) if rdb.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='facts'").fetchone() else 0
   rule_count=int(rdb.execute("SELECT count(*) FROM rules").fetchone()[0]) if rdb.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rules'").fetchone() else 0
   trace_count=int(rdb.execute("SELECT count(*) FROM reasoning_trace_artifacts").fetchone()[0]) if rdb.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reasoning_trace_artifacts'").fetchone() else 0
   rdb.close()
  except sqlite3.Error: pass
 return {"memoryCount":memory_count,"sourceEventCount":source_count,"factCount":fact_count,"ruleCount":rule_count,"traceCount":trace_count,"reasoning":"bounded_rules_available" if (fact_count or rule_count) else "unavailable_no_rule_records","planning":"proposal_only","safety":"avatar_intent_boundary"}
def thinking_snapshot(rev=1,phase=0):
 runtime=runtime_projection()
 nodes=[]
 for i,n in enumerate(THINKING_NODES):
  x=dict(n); x["energy"]=round(max(.05,min(1,n["energy"]+.06*((i+phase)%4-1))),3); x["updatedAt"]=int(time.time()*1000)
  if x["id"]=="memory": x["label"]="Memory store · %d records" % runtime["memoryCount"]; x["source"]="/srv/elia_ai/data/elia.sqlite3"
  if x["id"]=="evidence": x["label"]="Source events · %d records" % runtime["sourceEventCount"]; x["source"]="/srv/elia_ai/data/elia.sqlite3"
  if x["id"]=="hypothesis":
   x["status"]="recorded_demo_proof" if runtime.get("traceCount",0)>0 else ("available_bounded_reasoning" if runtime["reasoning"]=="bounded_rules_available" else "unavailable_no_rule_records")
   x["label"]="Recorded demo proof · proposal stays a proposal" if runtime.get("traceCount",0)>0 else x["label"]
   x["runtime"]=runtime["reasoning"]
   x["artifact"]={"id":"reasoning-trace-d65435dc-7b6e-4755-8211-0a4d7306f77f","kind":"reasoning_trace","title":"Proposal can be shown as a proposal","url":"/v1/thinking/artifacts/artifact-hypothesis"} if runtime.get("traceCount",0)>0 else x.get("artifact")
  if x["id"]=="decision": x["status"]="proposal_only"; x["runtime"] = runtime["planning"]
  if x["id"]=="safety": x["status"]="active_bounded_boundary"; x["runtime"] = runtime["safety"]
  nodes.append(x)
 return {"schema":"ThinkingGraph.v1","graphId":"elia-runtime-thinking","revision":rev,"generatedAt":int(time.time()*1000),"retention":"ephemeral","demo":False,"runtime":runtime,"nodes":nodes,"edges":THINKING_EDGES,"capabilities":{"redactions":["private_chain_of_thought","credentials","raw_memory_content"],"inspectable":["structured_summary","bounded_counts","evidence_links","artifact"]}}
THINKING_ARTIFACTS={
 "artifact-question":{"id":"artifact-question","kind":"visualization","title":"Question state","summary":"A visual timeline of the active question and its current focus.","captureMode":"illustrative","demo":True,"frames":[{"at":0,"label":"question received","intensity":.7},{"at":1,"label":"scope bounded","intensity":.9}]},
 "artifact-memory":{"id":"artifact-memory","kind":"evidence","title":"Source memory","summary":"A source-linked memory card selected for this question.","source":"synthetic-demo-memory-001","captureMode":"illustrative","demo":True,"frames":[{"at":0,"label":"memory retrieved","intensity":.62}]},
 "artifact-evidence":{"id":"artifact-evidence","kind":"visualization","title":"Evidence map","summary":"Evidence items and their support relationship.","captureMode":"illustrative","demo":True,"frames":[{"at":0,"label":"evidence assembled","intensity":.71},{"at":1,"label":"support checked","intensity":.8}]},
 "artifact-hypothesis":{"id":"artifact-hypothesis","kind":"visualization","title":"Hypothesis evolution","summary":"A bounded visual summary of candidate explanations.","captureMode":"illustrative","demo":True,"frames":[{"at":0,"label":"candidate formed","intensity":.55},{"at":1,"label":"confidence updated","intensity":.68}]},
 "artifact-decision":{"id":"artifact-decision","kind":"visualization","title":"Decision proposal","summary":"A proposed next step awaiting owner approval.","captureMode":"illustrative","demo":True,"frames":[{"at":0,"label":"proposal drafted","intensity":.58},{"at":1,"label":"approval required","intensity":.95}]}
}

PRESENCE_EDGES=[
 {"id":"observation-evidence","from":"observation","to":"evidence","kind":"supports","weight":0.8,"confidence":0.74},
 {"id":"evidence-goal","from":"evidence","to":"goal","kind":"supports","weight":0.86,"confidence":0.86},
 {"id":"goal-action","from":"goal","to":"action","kind":"enables","weight":0.72,"confidence":0.78},
 {"id":"safety-action","from":"safety","to":"action","kind":"constrains","weight":0.94,"confidence":0.97},
 {"id":"attention-inference","from":"attention","to":"inference","kind":"routes","weight":0.68,"confidence":0.7},
 {"id":"inference-evidence","from":"inference","to":"evidence","kind":"refines","weight":0.61,"confidence":0.7}
]
def presence_snapshot(rev=1,phase=0):
 nodes=[]
 for i,n in enumerate(PRESENCE_NODES):
  x=dict(n); x["energy"]=round(0.55+0.35*((i+phase)%5)/4,3); x["updatedAt"]=int(time.time()*1000); nodes.append(x)
 return {"schema":"PresenceGraph.v1","graphId":"elia-demo-equilibrium","revision":rev,"generatedAt":int(time.time()*1000),"retention":"ephemeral","demo":True,"nodes":nodes,"edges":PRESENCE_EDGES,"capabilities":{"redactions":["private_memory","raw_reasoning","credentials"]}}

def _parse_cookie(header):
    cookies = {}
    for part in (header or "").split(";"):
        if "=" in part:
            key, value = part.strip().split("=", 1)
            cookies[key] = value
    return cookies


def _profile_for_chat(profile_name=None):
    path = os.environ.get("ELIA_MODEL_PROFILES", "/srv/elia_ai/data/.elia-model-profiles.json")
    with open(path, encoding="utf-8") as handle:
        document = json.load(handle)
    profiles = document.get("profiles", document) if isinstance(document, dict) else {}
    name = profile_name or os.environ.get("ELIA_CHAT_PROFILE", "local")
    profile = profiles.get(name)
    if not isinstance(profile, dict):
        raise RuntimeError("chat_profile_unavailable")
    endpoint = profile.get("endpoint", "")
    parsed = urllib.parse.urlsplit(endpoint)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError("chat_endpoint_not_loopback")
    model = profile.get("model")
    api_key_env = profile.get("api_key_env")
    secret = os.environ.get(api_key_env, "") if isinstance(api_key_env, str) else ""
    return endpoint, model, secret


def _chat_completion(messages, json_mode=False, max_tokens=700, profile_name=None):
    endpoint, model, secret = _profile_for_chat(profile_name)
    payload = {
        "messages": messages,
        "temperature": 0,
        "top_p": 1,
        "max_tokens": max_tokens,
        "cache_prompt": True,
        "stream": False,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    if model:
        payload["model"] = model
    payload["chat_template_kwargs"] = {"enable_thinking": False}
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(endpoint, data=body, method="POST", headers={"Content-Type": "application/json"})
    if secret:
        request.add_header("Authorization", "Bearer " + secret)
    with urllib.request.urlopen(request, timeout=90) as response:
        result = json.loads(response.read(MAX_BODY).decode("utf-8"))
    choices = result.get("choices") if isinstance(result, dict) else None
    message = choices[0].get("message") if isinstance(choices, list) and choices else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("empty_model_response")
    return content.strip()[:12000]


def _quick_reply_completion(messages):
    return _chat_completion(
        _compact_fast_chat_messages(messages),
        max_tokens=64,
        profile_name="local-fast",
    )


def _compact_fast_chat_messages(messages, max_chars=6000):
    """Keep system instructions and the newest Chat context within a fixed budget."""
    if not isinstance(messages, list):
        raise C3CloudRequestError("invalid_messages")
    selected = set()
    used = 0
    for index, item in enumerate(messages):
        if not isinstance(item, dict):
            raise C3CloudRequestError("invalid_messages")
        if item.get("role") in ("system", "developer"):
            content = item.get("content", "")
            if not isinstance(content, str):
                raise C3CloudRequestError("invalid_messages")
            selected.add(index)
            used += len(content)
    if used > max_chars:
        raise C3CloudRequestError("chat_context_too_large")

    included_recent_message = False
    for index in range(len(messages) - 1, -1, -1):
        if index in selected:
            continue
        content = messages[index].get("content", "")
        if not isinstance(content, str):
            raise C3CloudRequestError("invalid_messages")
        if used + len(content) > max_chars:
            if not included_recent_message:
                raise C3CloudRequestError("chat_context_too_large")
            break
        selected.add(index)
        used += len(content)
        included_recent_message = True
    return [item for index, item in enumerate(messages) if index in selected]


class Handler(BaseHTTPRequestHandler):
 server_version="ELIAWeb/1.1"
 def log_message(self,fmt,*args):
  # Request metadata is useful for operations, but chat contents and tokens never enter logs.
  super().log_message("%s",fmt % args)
 def _send(self,status,payload,content_type="application/json",headers=None):
  data=payload if isinstance(payload,bytes) else json.dumps(payload,separators=(",",":")).encode()
  self.send_response(status); self.send_header("Content-Type",content_type); self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store")
  self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
  if headers:
   for key,value in headers.items(): self.send_header(key,value)
  self.end_headers(); self.wfile.write(data)
 def _session_id(self):
  value=_parse_cookie(self.headers.get("Cookie","")).get("ELIA_SESSION")
  if not value:return None
  now=time.time()
  with SESSION_LOCK:
   record=SESSIONS.get(value)
   if not isinstance(record,dict):return None
   if record.get("expires",0)<now:
    SESSIONS.pop(value,None); return None
   record["expires"]=now+SESSION_TTL
  return value
 def _bearer_authorized(self):
  auth=self.headers.get("Authorization","")
  return bool(TOKEN and hmac.compare_digest(auth,"Bearer "+TOKEN))
 def _authorized(self):
  return self._bearer_authorized() or self._session_id() is not None
 def _body(self,max_bytes=MAX_BODY):
  try:length=int(self.headers.get("Content-Length","-1"))
  except ValueError:length=-1
  if length<0: raise ValueError("body_length_required")
  if length>max_bytes: raise OverflowError("body_too_large")
  value=json.loads(self.rfile.read(length).decode("utf-8"))
  if not isinstance(value,dict): raise ValueError("json_object_required")
  return value
 def _chat_messages(self,payload):
  incoming=payload.get("messages")
  if not isinstance(incoming,list) or not incoming or len(incoming)>MAX_CHAT_MESSAGES:return None
  messages=[]
  total=0
  for item in incoming:
   if not isinstance(item,dict) or item.get("role") not in ("user","assistant") or not isinstance(item.get("content"),str):return None
   content=item["content"].strip()
   if not content or len(content)>MAX_CHAT_INPUT:return None
   total+=len(content)
   if total>MAX_CHAT_CHARS:return None
   messages.append({"role":item["role"],"content":content})
  if incoming[-1].get("role")!="user":return None
  return messages
 def do_GET(self):
  if self.path=="/health": return self._send(200,{"status":"ok","service":"elia","avatar_intents":True,"chat":True})
  if self.path=="/v1/models":
   if not self._bearer_authorized():return self._send(401,{"error":{"message":"unauthorized","type":"authentication_error"}})
   return self._send(200,model_catalog())
  if self.path=="/v1/session": return self._send(200,{"authenticated":self._session_id() is not None})
  if self.path=="/v1/presence/snapshot": return self._send(200,presence_snapshot())
  if self.path=="/v1/thinking/snapshot": return self._send(200,thinking_snapshot())
  if self.path=="/v1/thinking/seed-proposal": return self._send(200,seed_proposal())
  if self.path.startswith("/v1/thinking/traces/reasoning") or self.path=="/v1/thinking/artifacts/artifact-hypothesis":
   query=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("query",["may_present_proposal(wave_gesture)"])[0]
   trace=reasoning_trace(query); trace.update({"id":trace.get("runId","artifact-hypothesis"),"kind":"reasoning_trace","captureMode":"recorded" if trace["status"]=="recorded" else "unavailable","demo":True})
   if query=="may_present_proposal(wave_gesture)" and trace["status"]=="recorded": trace["proofCheck"]=check_reasoning_trace(trace)
   return self._send(200,trace)
  if self.path.startswith("/v1/thinking/artifacts/"):
   artifact=THINKING_ARTIFACTS.get(self.path.rsplit("/",1)[-1]); return self._send(200,artifact) if artifact else self._send(404,{"error":"artifact_not_found"})
  if self.path=="/v1/thinking/stream":
   self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.send_header("Cache-Control","no-cache"); self.send_header("Connection","keep-alive"); self.send_header("X-Accel-Buffering","no"); self.end_headers()
   for seq in range(1,16):
    payload=json.dumps(thinking_snapshot(seq,seq),separators=(",",":")); self.wfile.write(("id: "+str(seq)+"\nevent: thinking\ndata: "+payload+"\n\n").encode()); self.wfile.flush(); time.sleep(2)
   return
  if self.path=="/v1/presence/stream":
   self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.send_header("Cache-Control","no-cache"); self.send_header("Connection","keep-alive"); self.send_header("X-Accel-Buffering","no"); self.end_headers()
   for seq in range(1,16):
    payload=json.dumps(presence_snapshot(seq,seq),separators=(",",":")); self.wfile.write(("id: "+str(seq)+"\nevent: snapshot\ndata: "+payload+"\n\n").encode()); self.wfile.flush(); time.sleep(2)
   return
  if self.path in FILES:
   p=ROOT/FILES[self.path]
   if p.exists(): return self._send(200,p.read_bytes(),"text/html; charset=utf-8" if self.path=="/" else ("text/css; charset=utf-8" if self.path.endswith("css") else ("model/gltf-binary" if self.path.endswith(".glb") else "application/javascript; charset=utf-8")))
  return self._send(404,{"error":"not_found"})
 def do_POST(self):
  if self.path=="/v1/chat/completions":
   global AGENT_AFFECT_REVISION
   if not self._bearer_authorized():return self._send(401,{"error":{"message":"unauthorized","type":"authentication_error"}})
   try: payload=self._body(MAX_AGENT_BODY)
   except OverflowError:return self._send(413,{"error":{"message":"body_too_large","type":"invalid_request_error"}})
   except (ValueError,UnicodeError,json.JSONDecodeError):return self._send(400,{"error":{"message":"invalid_json","type":"invalid_request_error"}})
   with AGENT_AFFECT_LOCK:
    affect=dict(AGENT_AFFECT)
    affect_revision=AGENT_AFFECT_REVISION
   try:
    agent_mode = bool(payload.get("tools"))
    def model_call(batch):
     if agent_mode:
      return _chat_completion(batch,json_mode=True,profile_name="local")
     return _chat_completion(_compact_fast_chat_messages(batch),json_mode=True,profile_name="local-fast")
    completion,next_affect=complete_request(
     payload,CHAT_COGNITIVE_LOOP,affect,model_call,
     quick_reply_call=_quick_reply_completion
    )
   except C3CloudRequestError as exc:
    return self._send(400,{"error":{"message":str(exc),"type":"invalid_request_error"}})
   except Exception as exc:
    failure_code={
     "JSONDecodeError":"model_response_invalid_json",
     "HTTPError":"model_service_http_error",
     "URLError":"model_service_unreachable",
     "TimeoutError":"model_service_timeout",
     "C3CloudModelOutputError":"agent_tool_output_invalid",
     "CognitiveLoopError":"reflection_output_invalid",
    }.get(type(exc).__name__,"elia_agent_unavailable")
    return self._send(503,{"error":{"message":"elia_agent_unavailable","type":"server_error","code":failure_code}})
   if next_affect!=affect:
    with AGENT_AFFECT_LOCK:
     if AGENT_AFFECT_REVISION==affect_revision:
      AGENT_AFFECT.clear(); AGENT_AFFECT.update(next_affect)
      AGENT_AFFECT_REVISION+=1
   return self._send(200,completion)
  if self.path=="/v1/session":
   try: payload=self._body()
   except OverflowError:return self._send(413,{"error":"body_too_large"})
   except (ValueError,UnicodeError,json.JSONDecodeError):return self._send(400,{"error":"invalid_json"})
   supplied=payload.get("token")
   if not isinstance(supplied,str) or not TOKEN or not hmac.compare_digest(supplied,TOKEN):return self._send(401,{"error":"unauthorized"})
   session=secrets.token_urlsafe(32)
   with SESSION_LOCK: SESSIONS[session]={"expires":time.time()+SESSION_TTL,"affect":initial_affect_state()}
   return self._send(200,{"authenticated":True},headers={"Set-Cookie":"ELIA_SESSION="+session+"; Path=/; Max-Age="+str(SESSION_TTL)+"; HttpOnly; Secure; SameSite=Strict"})
  if self.path=="/v1/chat/reset":
   if not self._authorized():return self._send(401,{"error":"unauthorized"})
   session=self._session_id()
   if session:
    with SESSION_LOCK:
     record=SESSIONS.get(session)
     if isinstance(record,dict):record["affect"]=initial_affect_state()
   return self._send(200,{"reset":True})
  if self.path=="/v1/chat":
   if not self._authorized():return self._send(401,{"error":"unauthorized"})
   try: payload=self._body()
   except OverflowError:return self._send(413,{"error":"body_too_large"})
   except (ValueError,UnicodeError,json.JSONDecodeError):return self._send(400,{"error":"invalid_json"})
   messages=self._chat_messages(payload)
   if messages is None:return self._send(400,{"error":"invalid_messages"})
   session=self._session_id()
   with SESSION_LOCK:
    record=SESSIONS.get(session) if session else None
    affect=dict(record.get("affect",{})) if isinstance(record,dict) else initial_affect_state()
   try:
    cycle=CHAT_COGNITIVE_LOOP.process_conversation(
     messages,affect,lambda batch:_chat_completion(batch,json_mode=True))
   except Exception:return self._send(503,{"error":"chat_unavailable"})
   if session:
    with SESSION_LOCK:
     record=SESSIONS.get(session)
     if isinstance(record,dict):record["affect"]=cycle["affect"]
   return self._send(200,{"reply":cycle["reply"],
    "cognition":{"schema":cycle["schema"],"affect":cycle["affect"],"reflection":cycle["reflection"]},
    "profile":os.environ.get("ELIA_CHAT_PROFILE","local")})
  if self.path!="/v1/avatar/intent": return self._send(404,{"error":"not_found"})
  if not TOKEN or self.headers.get("Authorization","")!="Bearer "+TOKEN: return self._send(401,{"error":"unauthorized"})
  try:
   payload=self._body()
   return self._send(200,compile_intent(payload.get("intent",""),payload.get("animation",""),payload.get("reasoning_status","unknown"),payload.get("preconditions",[]),payload.get("known_facts",[]),payload.get("allowed_transitions",[]),payload.get("current_state","idle"),payload.get("safe_state","idle")))
  except OverflowError:return self._send(413,{"error":"body_too_large"})
  except (ValueError,UnicodeError,json.JSONDecodeError):return self._send(400,{"error":"invalid_json"})
  except Exception as exc:return self._send(400,{"error":str(exc)})


if __name__=="__main__":
 if not TOKEN:raise SystemExit("ELIA_WEB_TOKEN is required")
 ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
