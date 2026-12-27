// Cases sent to a human, urgent ones first ("urgent" sorts after "normal", so -1).
db.decision_logs.find(
  { needs_human: true },
  { _id: 0, customer: 1, action: 1, reason: 1, "human_case.priority": 1 }
).sort({ "human_case.priority": -1 })
