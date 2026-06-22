بوت أسد التداول التجريبي

المهمة:
- يعطي إشارات تعليمية بناءً على EMA50 + RSI + MACD.
- الأوامر: /start /scan /pairs /help
- يعمل على Render كـ Worker.

المهم:
- لا ترفع التوكن داخل GitHub.
- ضع BOT_TOKEN و CHAT_ID في Render كمتغيرات بيئة.
- الإشارات للتجربة فقط وليست ضمان ربح.

طريقة الحصول على CHAT_ID:
1) شغل البوت على Render بعد وضع BOT_TOKEN.
2) أرسل /start للبوت في تيليجرام.
3) افتح هذا الرابط في المتصفح مع استبدال TOKEN:
https://api.telegram.org/botTOKEN/getUpdates
4) ابحث عن chat ثم id وانسخه وضعه في Render باسم CHAT_ID.
