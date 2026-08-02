# parkAI Quick Demo Script

## Demo goal

Show the complete user journey in about 5 to 7 minutes:

```text
Sign in -> choose a photo -> record an observed rule -> scan
-> explain the result -> reopen it from History -> show Settings
```

Keep the explanation focused on what the audience can see and why it is useful. Do not explain model names, code files, thresholds, or database tables unless someone asks.

## Before the presentation

- Open the app and confirm the status says **Ready**.
- Use a prepared account so email confirmation does not interrupt the demo.
- Prepare one clear parking photo and one blurry or difficult photo.
- Use a consented or fictional image. Do not show real private plates, faces, or exact locations without permission.
- Know which parking rule you will select before starting.
- Keep a screenshot or short recording in case the connection is unavailable.

## Live script

### 1. Introduce the prototype — about 20 seconds

Say:

> This is parkAI, a mobile-style parking review app. It helps a person examine a parking photo, read a license plate when the image supports it, record the parking rule they observed, and keep the result for later review.
>
> The important point is that the app assists the reviewer. It does not make a final legal decision or automatically accuse a vehicle of a violation.

### 2. Sign in — about 30 seconds

Action: Sign in with the prepared account.

Say:

> I will start by signing in. This gives each person their own private scan history.

Point to the user icon or Settings if useful:

> The account identity is shown here, and I can sign out at any time.

Check:

- Scan page opens.
- User identity is visible in Settings.
- Top status says **Ready**.

If the audience asks about account creation:

> A new user can switch to Create account, provide a name, email, and password, and confirm the email if the account service requests it.

### 3. Choose a parking photo — about 30 seconds

Action: Select the clear prepared JPEG or PNG.

Say:

> I will now choose a parking-scene photo. The app accepts standard JPEG or PNG images and checks that the file is usable before scanning.

Check:

- Preview appears.
- The parking checklist appears after the photo is chosen.
- The Scan button becomes available.

Optional quick negative test, only if time allows:

> If I choose an unsupported file, the app explains what kind of image is required instead of trying to process it.

### 4. Record the observed parking rule — about 45 seconds

Action: Open **View example** for one rule, close it, and select the rule.

Say:

> Before scanning, I record what I personally observed. The guide explains the rule, shows an example, and reminds me what I should verify.
>
> This is reviewer input. The system is not claiming that the AI discovered the violation. It simply keeps my observation together with the image evidence.

Check:

- The guide opens and closes.
- The chosen rule is selected.
- The legal reference is visible in the guide.

### 5. Scan the image — about 60 seconds

Action: Press **Scan** once.

Say while it processes:

> I will press Scan once. During processing, the app prevents accidental duplicate scans and keeps the selected information together.
>
> It checks the scene, looks for a plate, reads the clearest text it can find, and then shows how certain or uncertain the result is.

Check:

- Button changes to a processing state.
- The result appears when processing finishes.
- The screen scrolls to the completed result.

### 6. Explain the result — about 90 seconds

Start at the original image.

Say:

> This is the original photo used as the evidence. The result is organized so I can review the image first, then the plate information, the recorded rule, and the photo details.

Point to the plate state.

If confirmed:

> **Plate confirmed** means the app found a plate-like region and the text passed its format and readability checks. The detector match and OCR confidence are supporting signals; they are not a legal decision or a guarantee of identity.

If possible:

> **Possible plate region** means the app found something that may be a plate, but the text was not clear enough to confirm. This is intentionally cautious.

Point to the vehicle message if shown:

> If no plate is found, the app distinguishes between a supported vehicle with no readable plate and a scene where no supported vehicle was detected. That wording prevents the app from claiming that no vehicle exists when the image is simply difficult.

Point to the recorded rule.

> The parking rule shown here is the one I selected as the reviewer. The app keeps it with the scan so the context is not lost.

Point to Image details and Photo location.

> The app also shows capture time, camera information, image size, and location when those details are available in the photo. If they are missing, it clearly says they are unavailable instead of treating that as a scan failure.

### 7. Reopen the scan from History — about 45 seconds

Action: Open **History**, then open the newest scan.

Say:

> I will now check whether I can find this scan again. History shows the newest records first, and I can reopen the complete review instead of processing the photo again.
>
> The history belongs to the signed-in account, so another user should not see these records.

Check:

- The newest scan appears.
- The thumbnail and plate text are shown when available.
- Opening the row returns to the result view.

Optional privacy proof:

> If needed, I can sign out, sign in with a second account, and show that this record is not visible there.

### 8. Show Settings and sign out — about 20 seconds

Action: Open **Settings**. Do not sign out unless you want to end the demo.

Say:

> Settings shows who is signed in and provides a clear sign-out action. This completes the basic account journey.

### 9. Show one uncertain case — about 45 seconds

Action: Return to Scan and select the prepared blurry or difficult image.

Say:

> I will finish with a difficult image. A useful system should explain uncertainty, not force every image into a confident answer.

If the result is possible:

> Here the app reports a possible plate region because the image is not strong enough to verify the characters.

If the result is no plate:

> Here the app recommends a closer, sharper photo with the full plate visible. It does not claim that the vehicle has no plate.

## Simple closing statement — about 20 seconds

Say:

> In summary, parkAI connects four parts of the review: a signed-in user, a parking photo, cautious plate evidence, and a reviewer-recorded parking rule. It also preserves useful image details and makes the result easy to find again. Its main limitation is that image quality, supported plate formats, and supported vehicle types affect what can be confirmed, so the final review still belongs to a human.

## Words to use consistently

Use:

- “reviewer-recorded violation”
- “plate evidence”
- “possible plate region”
- “supported vehicle”
- “available photo metadata”
- “private scan history”

Avoid:

- “The AI detected the violation.”
- “The plate is definitely correct.”
- “No vehicle exists.”
- “The app works fully offline.”
- “This result is final legal proof.”

## Quick recovery lines

| What happens | What to say |
|---|---|
| Status says Offline | “The app is showing its safe offline state. I will use the prepared recording and continue explaining the same user flow.” |
| Status says Limited | “The core screen is still available, but one supporting service is unavailable. The app explains that limitation instead of hiding it.” |
| Scan takes too long | “Processing time depends on the device and image. I will use the prepared result while the service recovers.” |
| History is empty | “This account has no saved scans yet. The intended next action is to return to Scan and create the first one.” |
| Plate is not confirmed | “That is an expected safety state: the image contains insufficient evidence for a reliable text confirmation.” |
| GPS is unavailable | “The image does not contain usable GPS metadata. The scan can still be reviewed normally.” |

## Final feature checklist

- [ ] Sign in works.
- [ ] Account identity appears in Settings.
- [ ] Ready/offline/limited status is understandable.
- [ ] JPEG/PNG image can be selected and previewed.
- [ ] Invalid image feedback works.
- [ ] Parking-rule guide opens and closes.
- [ ] Reviewer can select a rule.
- [ ] Scan starts and completes.
- [ ] Plate result has a clear state.
- [ ] Vehicle/no-vehicle guidance is understandable.
- [ ] Recorded rule appears in the result.
- [ ] Metadata and location states are clear.
- [ ] Scan appears in History.
- [ ] History item can be reopened.
- [ ] Settings shows identity and sign-out.
- [ ] At least one uncertain image produces a cautious result.
