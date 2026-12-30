# Drishti AI · Technical presentation

## Six-slide outline

1. **The field problem.** A noisy voice note, a photograph and an older work order can all tell different stories. Give the reviewer the source of each fact.
2. **The worker's experience.** Show the fictional assignment. Record a bilingual note, confirm the transcript, then add a photo. The next question follows the missing checklist item.
3. **When sources disagree.** Show 4580 beside 4850. Demonstrate the blocked submission, a corrected note, the previous version and the recalculated difference.
4. **System design.** Show the architecture diagram. Explain optional cloud adapters, local inference, optimistic database revisions and scoped evidence access.
5. **Evaluation.** Present the small raw baseline and held-out outcomes. Show the missed audio reading alongside the correct ID. Explain the noisy input and blurred image tests.
6. **What needs human review.** Show escalation, the downloadable report, and the work needed to validate the organizer's pack.

## Judge questions

**Why use deterministic rules?** A meter identifier must agree with the work order. A comparison and a subtraction are auditable and testable. A generative model cannot waive either condition.

**Can one photograph satisfy two steps?** Yes, if both the identifier and register are readable. Two separate images can provide them too. A second conflicting value prevents submission.

**What happens when OCR is wrong?** The worker can inspect the original and enhanced views, select a region and replace the source. Both versions remain available. An unresolved discrepancy goes to a reviewer.

**What makes the workflow adaptive?** Revalidation after each turn recomputes the missing fields and competing values. The next prompt uses the highest-priority current issue or the next incomplete step. The system does not rely on a free-form model for routing.

**How strong is the multilingual result?** The parser handled the supplied typed examples. Recognition failed on the reading in both synthetic English clips. We have no measured accuracy for Indian field recordings. Audio requires confirmation.

**What does inference cost?** The reported local runs had no API charge. Compute and hosting are unpriced. Optional provider estimates need operator-supplied rates. A paid cost estimate without those inputs would be misleading.

**Can the AI decide a device is safe?** No. The reviewer receives the evidence and can record feedback. The application only labels documentation reviewed.

**What would you test next?** Use consented recordings across regions and devices, meter designs with glare and partial occlusion, revised organizer rules, concurrency tests and a blinded comparison with trained reviewers.
