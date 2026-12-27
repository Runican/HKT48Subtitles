# 261226 KIV4 Kokoten — POSTMORTEM (v01 → v02)

Review batch from the user's v01 notes. Order follows the user's message.

## 1. `0:06:38`
- **Cue:** `0:06:38.04` "Please check out City Joho Fukuoka!" unchanged; confirmed and doubt cleared.
- **Why it failed:** The original ASR garbled the magazine title, so the correct provisional wording was left flagged. The user heard "city joho fukuoka check onegaishimasu".
- **Next time:** When a garbled phrase ends in 「チェックお願いします」 right after the magazine was identified, treat the locked title plus that request as the likely line.

## 2. `0:15:29–0:15:38`
- **Cue:** `0:15:29.22` "Takapi-san" unchanged; confirmed. The separate doubts about ポール and 選手/天使 remain.
- **Why it failed:** No public source confirmed the listener's radio name たかぴーさん, so it was flagged even though the user hears the same name.
- **Next time:** Keep unverified listener radio names as a light doubt only; don't map them to members.

## 3. `0:26:00`
- **Cue:** `0:26:00.39` 「じゃあ、サイア。」 "Okay, Saia." → 「じゃあ、サーヤ。」 "Okay, Saaya." (Takemoto Kurumi, already the speaker).
- **Why it failed:** ASR wrote サイア, and the earlier lore reading took the line as another proposed photo pose. Takemoto was asking Morisaki Saaya to choose the next pose.
- **Next time:** During a group photo, check whether 「じゃあ、…」 hands the choice to another member.

## 4. `0:30:06`
- **Cue:** `0:30:06.27` 「つゆきだー!」 → 「初雪だー!」; English "It's the first snow!" unchanged.
- **Why it failed:** The short third beat was transcribed unclearly by the full pass; the user heard "(h)atsu yuki da".
- **Next time:** On a short snow-related beat during the first-snow show, compare the sound with 初雪.

## 5. `0:32:02`
- **Cue:** `0:32:02.62` 「あやねいろとハタチお願いします」 "please shout \"Ayane iro!\" and \"Twenty!\"" → 「『あやね色』と『ハタチ』お願いします！」 "Please call out 'Ayane iro' and 'Twenty'!"
- **Why it failed:** The original ASR heard 「アヤネイラーとハタチお願いします」; v01 had mostly corrected it but still listed "Twenty!" as provisional. The user confirmed the setup.
- **Next time:** Use Ishii's own setup to identify which words the crowd will call out later in her intro.

## 6. `0:32:18.63–0:32:26.50`
- **Cue:** `0:32:18.63–0:32:19.79` "There are angels here too!" → `0:32:18.63–0:32:21.00` "Koko ni Datte Tenshi wa Iru is so much fun..."; added `0:32:21.90` Crowd "Twenty!"; `0:32:24.88` "I'm Ishii Ayane. Nice to meet you!" → `0:32:24.30` "I'm Ishii Ayane from Team KIV! Nice to meet you!"
- **Why it failed:** The full pass stopped after 「ここにだって天使がいる」, missed 「公演、すごく楽しい… ハタチ！」 and 「チームKIVの」, and wrote 「石井エンデです」. The 5.09 s gap before the name line was below the 8 s dropout threshold and above the 3 s rescan limit.
- **Next time:** Transcribe Ishii's third beat from this show's audio, since it changes every show; there is no need to ask Loremaster about that variable beat. Check the whole closing sequence through the team name.

## 7. `0:39:21`
- **Cue:** `0:39:21.86` 「…福岡ぴょこと橘こころです。」 → 「…こ、ここっぺこと立花心良です。」; "also known as Koko-ppe!" → "also known as Ko-Koko-ppe!"
- **Why it failed:** ASR turned Tachibana's stuttered 「ここっぺ」 into 「福岡ぴょこ」. v01 corrected the English nickname but left the rejected Japanese and smoothed out the stutter.
- **Next time:** When ASR inserts an odd word just before 「こと」 in a member's name line, consider a stutter on her nickname.

## 8. `1:10:50`
- **Cue:** `1:10:50.22` 「雪入れってことですか」 "You mean you landed in the snow?" → 「雪入れてってことですか?」 "You mean put snow in it?"
- **Why it failed:** v01 guessed a meaning that fit Yasui Hina's fall instead of translating the verb 入れる. The user heard "yuki irete koto desu ka?".
- **Next time:** For a quick reaction ending in 「ってことですか」, translate the verb as spoken and flag it if the meaning is still unclear.

## 9. `1:29:38`
- **Cue:** `1:29:38.30` 「これからもぜひ私たち 警報の応援をよろしくお願いします」 "Please continue to support us in Team KIV!" → 「で、はい、これからもぜひ私たちKIVの応援をよろしくお願いします」 "So yes, please keep supporting us, Team KIV!" (Fukui Karen).
- **Why it failed:** ASR heard KIV as 警報 and dropped the opening 「で、はい」. The English had guessed Team KIV correctly but left it as a doubt.
- **Next time:** Listen for 応援をよろしくお願いします at the end of an MC; the garbled word before の is often the team name.

## 10. `1:29:41.80`
- **Cue:** `1:29:41.80` "Thank you very much!" unchanged text; Member → Fukui Karen.
- **Why it failed:** Diarizer was unsure about this short 0.62 s thank-you, so it was left as Member even though it immediately ends Fukui's appeal.
- **Next time:** A thank-you directly after a member's request for support is likely the same member finishing her turn.

## 11. `1:29:44.78`
- **Cue:** `1:29:44.78` 「あれ彼ね シンポジーじゃないですか?」 "Hey, Karen, that was your new position, right?" → 「あれ、かれんれん新ポジじゃないですか?」 "Wait, isn't that a new position for Karen-ren?" (Ihara Hanna).
- **Why it failed:** ASR heard かれんれん as 彼ね and シンポジ as シンポジー. The English dropped part of the nickname and changed the question into a statement.
- **Next time:** When a line follows a member taking over someone else's part, listen for シンポジ and the full nickname.

## 12. `1:37:15–1:38:01`
- **Cue:** `1:37:15–1:38:01` nine encore-break announcement cues: Member → Crowd. The existing Crowd reply is unchanged.
- **Why it failed:** Diarizer could not match the announcement to the main cast, so the cues were left as Member. The user said these encore-break calls are almost always from the audience.
- **Next time:** For an encore-break announcement or call that doesn't match any member's voice, consider an audience member before leaving it as Member.

## 13. `1:52:02`
- **Cue:** `1:52:02.86` 「アキュー様」 "Akyu-sama" → 「秋吉様」 "Akiyoshi-sama" (Ihara Hanna, already the speaker).
- **Why it failed:** ASR took Ihara Hanna's swallowed syllables as a separate nickname, アキュー様.
- **Next time:** When an unknown name plus 様 follows another member's story, check whether the speaker slurred that member's surname.

## 14. `2:11:14`
- **Cue:** `2:11:14.20` 「麗麗の声」 "Reirei's voice" → 「かれんれんの声」 "Karen-ren's voice".
- **Why it failed:** ASR caught only the end of かれんれん; the new crops also heard りんりん.
- **Next time:** When one member echoes the previous member's sentence, listen for the previous speaker's nickname in the swapped slot.

## 15. `2:12:11`
- **Cue:** `2:12:11.48` 「糸おかし!」 → 「いとをかし!」; "How utterly charming!" unchanged.
- **Why it failed:** ASR wrote the classical phrase as the homophone 糸おかし. Loremaster had already identified the phrase, but v01 corrected only the English.
- **Next time:** When a member answers in archaic language after the time-travel MC, use the classical spelling already established for that callback.

## 16. `0:05:10–0:05:19`
- **Cue:** Added four cues at `0:05:08.84–0:05:16.20`: Yamakawa Maria "Hey, hey, Nacchi, Nacchi!"; Tsurukawa Nachi "What?"; Yamakawa Maria "Do you know who built Kinkaku-ji?"; Tsurukawa Nachi "Of course I know that!"
- **Why it failed:** The spoken skit began at 0:05:08.84, but `zenza_song_talk` started at 0:05:15. The nearest earlier finder probe was at 0:02:50–0:03:14, and the next began at 0:05:20. Even inside the segment, the VAD-on full pass produced nothing before 0:05:16.50 over the music. The preceding time was marked as an allowed song gap, so the gate didn't flag it. Both raw VAD-off crops recovered the dialogue clearly.
- **Next time:** When the first cue of a mid-song skit answers a question that isn't subtitled, crop backward into the song to find the start of the dialogue.

## 17. `0:05:23.58`
- **Cue:** `0:05:23.58` 「なんて言ってホントにお子ちゃまだね」 "Just kidding! You're really such a child!" → 「なっちって本当におこちゃまだね」 "Nacchi, you really are such a kid, huh?"
- **Why it failed:** The full pass heard なっちって as なんて言って. An earlier finder probe had actually recorded 「なっちって本当におこちゃまだね」, but it wasn't compared with the final cue.
- **Next time:** If a teasing line addresses someone, check that the opening sounds aren't the person's nickname.

## 18. `0:32:08.92–0:32:15.77`
- **Cue:** Added four cues at `0:32:09.52–0:32:15.77`: Ishii Ayane "This tone is...?"; Crowd "Ayane iro!"; Ishii Ayane "And your heart too is...?"; Crowd "Ayane iro!"
- **Why it failed:** The whole catchphrase was already absent from the original VAD-on ASR chunk, so it wasn't removed later. A recheck with Silero VAD found no speech spans in this interval, while both VAD-off crops recovered the full call-and-response. The 6.85 s gap fell between the two recovery passes: dropout repair only checked gaps of 8 s or more, and rescan only checked gaps up to 3 s.
- **Next time:** After a member tells the crowd what to shout and says 「行きます」, check any silent-looking gap before her thank-you with a VAD-off crop.

## 19. `0:38:24.06`
- **Cue:** `0:38:24.06` `much closer to Tanaka Yuri-san,` → `much closer to Tanaka Iori-san,` (Izawa Miyu).
- **Why it failed:** ASR misheard 田中伊桜莉さん (Tanaka Iori, the only Tanaka in HKT48 / this show's cast) as 田中祐梨さん (and crops drifted between 田中いおに and 田中祐美).
- **Next time:** When a full name is split across cue boundaries and doesn't match the cast, crop the whole name before choosing a member.

## 20. `2:03:56.12–2:04:10`
- **Cue:** Added four cues at `2:03:56.90–2:04:07.90` (Takemoto Kurumi): "There's not much left of 2026, but..."; "Now, can you shout from deep down?"; "Now, please listen to"; "Saikyou Idol Yoroshiku!"
- **Why it failed:** The `outro` segment ended at 2:04:00, cutting off the final-song introduction. Within the segment, the VAD-on full pass stopped after 「ラスト」 at 2:03:56.90; the remaining 3.10 s was only a near-miss gap. Everything after 「ラスト」 was marked as an allowed final-song gap. Both raw VAD-off crops recovered the introduction.
- **Next time:** When the last cue before a song is a fragment such as 「ラスト」, crop forward until the song title is announced.

## Real pattern
All three missing spans were already absent from the original VAD-on large-v3 pass, and the recovery passes did not cover them. The two spans next to songs (0:05:10 and 2:03:56) were cut off by talk-segment boundaries and then hidden inside allowed song gaps. Ishii's catchphrase (0:32:08) fell into a 6.85 s gap, between rescan's 3 s maximum and the 8 s dropout threshold; the same gap-size hole also left Ishii's closing lines incomplete at 0:32:19.79–0:32:24.88. Raw VAD-off large-v3 crops recovered all of this speech, so vocal separation was not needed. For this show, the useful checks would have been to crop just outside the boundaries of talk segments embedded in or ending before songs, and to review unchecked 3–8 s gaps during member introductions.
