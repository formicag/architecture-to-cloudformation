# Baseline Results

Local run date: 2026-04-25

Models:

- OCR: `glm-ocr`
- Explanation and CloudFormation model: `qwen3-vl:8b-instruct`

| Diagram | Coverage | Missing labels |
| --- | ---: | --- |
| AWS Security Reference Architecture | 89% | Amazon VPC Lattice, Amazon EC2 |
| Workload Discovery on AWS | 94% | AWS Cost and Usage Report |
| Semiconductor Design on AWS | 88% | Amazon EFS, FSx |

The previous one-model baseline on the hardest diagram, using
`qwen3-vl:8b-instruct` for both OCR and explanation, reached 63% coverage.

Coverage is a lightweight expected-label check, not a full correctness proof.
The raw downloaded images and generated JSON reports are intentionally ignored
by git.
