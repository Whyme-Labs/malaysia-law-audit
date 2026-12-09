import assert from 'node:assert/strict';
import {classifyLine,scan} from './rule_cues.mjs';
const tests=[
  [
    "Where an applicant qualifies, the officer shall notify the applicant.",
    "duty"
  ],
  [
    "No person shall operate without a permit.",
    "prohibition"
  ],
  [
    "The authority shall not disclose the information.",
    "prohibition"
  ],
  [
    "The authority may approve the application.",
    "permission"
  ],
  [
    "The authority shall have the power to issue guidelines.",
    "permission"
  ],
  [
    "The person shall, on conviction, be liable to a fine.",
    "sanction"
  ],
  [
    "The person shall be deemed to hold a licence.",
    "legal_effect"
  ],
  [
    "The person shall not cease to hold office.",
    "legal_effect"
  ],
  [
    "The requirements shall be exempted from the rule.",
    "exemption"
  ],
  [
    "The request is subject to technical feasibility.",
    "condition"
  ],
  [
    "An applicant is entitled to a copy.",
    "right"
  ],
  [
    "For this section, \"record\" means any record that may be kept.",
    "definition"
  ],
  [
    "(j) such other information as the Registrar may require.",
    "embedded"
  ],
  [
    "The period as may be prescribed.",
    "embedded"
  ],
  [
    "A reference to section 2.",
    "none"
  ]
];
for(const [t,want] of tests) assert.equal(classifyLine(t).label,want,t);
assert.equal(scan('# Heading\nILLUSTRATIONS\nA shall pay B.\n')[0].label,'illustration');
assert.equal(scan('A shall notify B.').some(x=>x.ir_eligible),false);
console.log('17 synthetic regression assertions passed');
