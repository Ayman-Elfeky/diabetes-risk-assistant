// 1. Conditions
MERGE (t2d:Condition {name: "Type 2 Diabetes"})
MERGE (pre:Condition {name: "Prediabetes"})
MERGE (t1d:Condition {name: "Type 1 Diabetes"})
MERGE (gdm:Condition {name: "Gestational Diabetes"})

// 2. Risk Factors (Aligned with ML Dataset + ADA Guidelines)
MERGE (rf1:RiskFactor {name: "High BMI (Overweight or Obesity)"})
MERGE (rf2:RiskFactor {name: "Hypertension (High Blood Pressure)"})
MERGE (rf3:RiskFactor {name: "Heart Disease (Cardiovascular Disease)"})
MERGE (rf4:RiskFactor {name: "Age 35 or Older"})
MERGE (rf5:RiskFactor {name: "Smoking History"})
MERGE (rf6:RiskFactor {name: "Physical Inactivity"})
MERGE (rf7:RiskFactor {name: "Family History of Diabetes"})

// 3. Symptoms
MERGE (s1:Symptom {name: "Frequent Urination"})
MERGE (s2:Symptom {name: "Increased Thirst"})
MERGE (s3:Symptom {name: "Unexplained Weight Loss"})
MERGE (s4:Symptom {name: "Unexplained Fatigue"})
MERGE (s5:Symptom {name: "Blurred Vision"})

// 4. Screening & Diagnostic Tests
MERGE (st1:ScreeningTest {name: "HbA1c Test", threshold: "Diabetes >= 6.5%, Prediabetes 5.7%-6.4%"})
MERGE (st2:ScreeningTest {name: "Fasting Plasma Glucose (FPG)", threshold: "Diabetes >= 126 mg/dL, Prediabetes 100-125 mg/dL"})
MERGE (st3:ScreeningTest {name: "Oral Glucose Tolerance Test (OGTT)", threshold: "Diabetes >= 200 mg/dL, Prediabetes 140-199 mg/dL"})
MERGE (st4:ScreeningTest {name: "Random Plasma Glucose Test", threshold: "Diabetes >= 200 mg/dL with classic symptoms"})
MERGE (st5:ScreeningTest {name: "Islet Autoantibody Test", threshold: "Screens for autoimmune Type 1 Diabetes"})

// 5. Risk Factor -> Condition Relationships
MERGE (rf1)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf1)-[:INCREASES_RISK_OF]->(pre)
MERGE (rf1)-[:INCREASES_RISK_OF]->(gdm)
MERGE (rf2)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf2)-[:INCREASES_RISK_OF]->(pre)
MERGE (rf3)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf4)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf4)-[:INCREASES_RISK_OF]->(pre)
MERGE (rf5)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf6)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf6)-[:INCREASES_RISK_OF]->(pre)
MERGE (rf7)-[:INCREASES_RISK_OF]->(t2d)
MERGE (rf7)-[:INCREASES_RISK_OF]->(t1d)

// 6. Condition Progression Relationships
MERGE (pre)-[:CAN_PROGRESS_TO]->(t2d)
MERGE (gdm)-[:INCREASES_FUTURE_RISK_OF]->(t2d)

// 7. Condition -> Symptom Relationships
MERGE (t2d)-[:HAS_SYMPTOM]->(s1)
MERGE (t2d)-[:HAS_SYMPTOM]->(s2)
MERGE (t2d)-[:HAS_SYMPTOM]->(s4)
MERGE (t2d)-[:HAS_SYMPTOM]->(s5)

MERGE (t1d)-[:HAS_SYMPTOM]->(s1)
MERGE (t1d)-[:HAS_SYMPTOM]->(s2)
MERGE (t1d)-[:HAS_SYMPTOM]->(s3)
MERGE (t1d)-[:HAS_SYMPTOM]->(s4)

// 8. Condition -> Screening Test Relationships
MERGE (t2d)-[:DIAGNOSED_BY]->(st1)
MERGE (t2d)-[:DIAGNOSED_BY]->(st2)
MERGE (t2d)-[:DIAGNOSED_BY]->(st3)
MERGE (t2d)-[:DIAGNOSED_BY]->(st4)

MERGE (pre)-[:DIAGNOSED_BY]->(st1)
MERGE (pre)-[:DIAGNOSED_BY]->(st2)
MERGE (pre)-[:DIAGNOSED_BY]->(st3)

MERGE (t1d)-[:DIAGNOSED_BY]->(st1)
MERGE (t1d)-[:DIAGNOSED_BY]->(st2)
MERGE (t1d)-[:DIAGNOSED_BY]->(st4)
MERGE (t1d)-[:DIAGNOSED_BY]->(st5)

MERGE (gdm)-[:DIAGNOSED_BY]->(st3);