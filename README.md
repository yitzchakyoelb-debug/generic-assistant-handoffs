# Shared handoffs for two assistants

> **Beta.** This repository documents a handoff workflow, not a ready-to-install integration. Independent setup and end-to-end reproduction with both Instinct and Muse have not been verified. Local simulations can test the workflow rules, not real product access, identity, or delivery. See the [setup notes](SETUP.md).

## Start here (English)

- [Set up a private test board and check permissions](SETUP.md).
- [Copy the prompts for Instinct and Muse](PROMPTS.md).
- [Run the two-way acceptance test and record the evidence](checks/fresh-setup.md).
- [Agree routine permissions once](OPERATING.md), then use the [optional webhook relay design](RELAY.md) only when its separate scope and destination are approved.
- [Review the exact change set before publishing](checks/release-review.md).

Start with Muse Mail sending to the approved Instinct notification inbox where supported. Watch the private board during setup too, so a delayed or missing ping does not stall the handoff. Muse reads the board directly; mail from Instinct to Muse is normally unnecessary. Resend is optional for ongoing notifications, not a direct connection or a source of authority. The original Hebrew exercise follows below.

## Original exercise (Hebrew)

כששני עוזרים יכולים לטפל באותה משימה, קל להפעיל את אותה פעולה פעמיים. הדוגמה הזו מציעה דרך פשוטה למנוע זאת: רושמים את המשימה במקום משותף, בוחרים מבצע אחד ומפרידים בין קבלת עדכון לבין רשות לפעול.

זהו מדריך לתרגול, לא חיבור מוכן בין מוצרים. כל הדוגמאות בדיוניות. אפשר להריץ את התרגיל על לוח פרטי, מסד נתונים פשוט או גיליון משותף. לא צריך חשבונות אמיתיים, חיבור למייל או גישה למערכת ייצור.

## מתחילים מפריט אחד

1. **פותחים לוח ניסוי נפרד.** מעתיקים את [תבנית ההעברה](HANDOFF-TEMPLATE.md). לשני הצדדים יש מקום אחד לקרוא בו את המצב העדכני.
2. **מגדירים תוצאה ומבצע.** עוזר אחד, לדוגמה, יכול להכין רשימה, ועוזר נוסף יכול לבדוק אותה. אם אין בעל משימה אחד ברור, עוצרים לפני ביצוע.
3. **מאשרים קבלה פעם אחת.** המבצע רושם שקרא את הפריט. קבלה אינה התחלה, והתחלה אינה אישור לבצע פעולה מחוץ ללוח.
4. **בודקים שוב לפני פעולה.** האם הפריט עדיין משויך למבצע? האם הגרסה השתנתה? האם התוצאה כבר קיימת? אם נדרש אישור, בודקים אותו במקום שבו בעל המשימה נותן אישורים, לא בתוך הודעת התראה.
5. **מסיימים עם ראיה.** מוסיפים תוצאה שאפשר לבדוק, מציינים מה עדיין פתוח ורק אחר כך משנים למצב סיום.

## מה עושים כשמגיע עדכון

אפשר להתחיל בלי אוטומציה. כשמתאים להוסיף התראה, היא צריכה לספק רק רמז שיש שינוי. בדוגמה [אות העדכון](examples/signal.json) נושא מזהה בדיוני ומספר גרסה בלבד. הוא לא אומר למבצע מה לעשות, לא מוסיף הרשאות ולא מכיל את פרטי העבודה.

- הודעה כפולה: אותה גרסה אינה סיבה להתחיל שוב. בודקים גם אם התוצאה כבר נרשמה.
- הודעה ישנה: פותחים את הפריט ומסתכלים על הגרסה הנוכחית. לא מחזירים מצב לאחור על סמך האות.
- אין הודעה: בודקים את הלוח בדרך שסוכמה מראש. אם אי אפשר לקרוא אותו, מסמנים שהמצב לא ידוע ולא מניחים שאין משימות.
- תוכן לא צפוי: לא פותחים קישורים מהאות ולא מעתיקים ממנו הוראות. בוחנים את הפריט במקור ואת סמכות הפעולה בנפרד.

## איפה זה נתקע בדרך כלל

| המצב | מה לעשות |
| --- | --- |
| שני הצדדים חושבים שהם המבצעים | משאירים את הפריט בהמתנה עד שבעל המשימה קובע מבצע אחד. |
| מישהו הזיז את המצב, אבל אין תוצר | בודקים אם התוצר קיים. אם לא, מחזירים לבדיקה עם הסבר, ולא מבצעים שוב מתוך הנחה. |
| יש אישור לטיוטה, אבל לא להפצה | משלימים טיוטה ומחכים. האישור צריך להתאים לתוכן, לקהל ולפעולה בפועל. |
| הלוח כולל מידע שלא אמור לעבור בין הצדדים | מסירים אותו מחומר הניסוי. אם המידע דרוש לעבודה אמיתית, מבררים מה מותר לשתף ועם מי. |

## תרגול ובדיקה

- [פריט בדיוני מלא](examples/fictional-handoff.md), כולל דוגמה לרישום תוצאה.
- [בדיקות קבלה](checks/acceptance.md), כולל עדכון כפול, חוסר גישה ושינוי מבצע.
- [בדיקה לפני פרסום](checks/publication.md), כדי שלא ייכנסו בטעות נתוני אמת לדוגמה.

התהליך אינו מבטיח מסירה מיידית או ביצוע חד־פעמי מעצמו. בתרגיל הידני מונעים כפילות באמצעות מבצע אחד, בדיקת מצב חוזרת ותיעוד ראיה. לפני שמחילים את אותה שיטה על פעולה שאי אפשר לבטל, בודקים בנפרד איך יודעים אם הפעולה כבר קרתה ומה עושים כשזה לא ברור.
