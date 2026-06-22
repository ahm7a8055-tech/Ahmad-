import os, json, asyncio, logging
from datetime import datetime
import pandas as pd
import yfinance as yf
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
BOT_TOKEN = os.environ.get('BOT_TOKEN','').strip()
CHAT_ID = os.environ.get('CHAT_ID','').strip()
INTERVAL_SECONDS = int(os.environ.get('INTERVAL_SECONDS','300'))  # كل 5 دقائق افتراضيًا
TIMEFRAME = os.environ.get('TIMEFRAME','1m')
PERIOD = os.environ.get('PERIOD','1d')

with open('pairs.json', 'r', encoding='utf-8') as f:
    PAIRS = json.load(f)['pairs']

def ema(series, span):
    return series.ewm(span=span, adjust=False).mean()

def rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, pd.NA)
    return 100 - (100 / (1 + rs))

def analyze(symbol):
    df = yf.download(symbol, period=PERIOD, interval=TIMEFRAME, progress=False, auto_adjust=True)
    if df is None or len(df) < 60:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        close = df['Close'].iloc[:,0]
    else:
        close = df['Close']
    close = close.dropna()
    ema50 = ema(close, 50)
    rsi14 = rsi(close, 14)
    macd = ema(close, 12) - ema(close, 26)
    signal = ema(macd, 9)

    price = float(close.iloc[-1])
    e = float(ema50.iloc[-1])
    r = float(rsi14.iloc[-1])
    m_now, s_now = float(macd.iloc[-1]), float(signal.iloc[-1])
    m_prev, s_prev = float(macd.iloc[-2]), float(signal.iloc[-2])

    bullish_cross = m_prev <= s_prev and m_now > s_now
    bearish_cross = m_prev >= s_prev and m_now < s_now

    buy_score = int(price > e) + int(r > 50) + int(m_now > s_now or bullish_cross)
    sell_score = int(price < e) + int(r < 50) + int(m_now < s_now or bearish_cross)

    if buy_score >= 3:
        action = 'شراء 🟢'
        stars = '⭐⭐⭐'
    elif sell_score >= 3:
        action = 'بيع 🔴'
        stars = '⭐⭐⭐'
    else:
        action = 'تجاوز ⚪'
        stars = '⭐' * max(buy_score, sell_score)

    return {
        'symbol': symbol, 'price': price, 'ema50': e, 'rsi': r,
        'macd': m_now, 'signal': s_now, 'action': action, 'stars': stars,
        'buy_score': buy_score, 'sell_score': sell_score
    }

def fmt(res):
    name = PAIRS.get(res['symbol'], res['symbol'])
    return (f"📊 أسد التداول - تجربة\n\n"
            f"الزوج: {name}\n"
            f"الإشارة: {res['action']}\n"
            f"القوة: {res['stars']}\n\n"
            f"السعر: {res['price']:.5f}\n"
            f"EMA50: {res['ema50']:.5f}\n"
            f"RSI: {res['rsi']:.1f}\n"
            f"MACD: {res['macd']:.6f}\n\n"
            f"شراء: {res['buy_score']}/3 | بيع: {res['sell_score']}/3\n"
            f"الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"تنبيه: هذه إشارات تعليمية للتجربة وليست ضمان ربح.")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "هلا بك في بوت أسد التداول التجريبي.\n"
        "الأوامر:\n/start بداية\n/scan فحص الآن\n/pairs الأزواج\n/help مساعدة"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("البوت يفحص EMA50 + RSI + MACD ويعطي شراء/بيع/تجاوز. للتجربة فقط.")

async def pairs_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "الأزواج الحالية:\n" + "\n".join([f"- {v} ({k})" for k,v in PAIRS.items()])
    await update.message.reply_text(text)

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("جاري الفحص...")
    for symbol in PAIRS:
        try:
            res = analyze(symbol)
            if res:
                await update.message.reply_text(fmt(res))
            else:
                await update.message.reply_text(f"لم أستطع جلب بيانات {symbol}")
        except Exception as e:
            logging.exception(e)
            await update.message.reply_text(f"خطأ في {symbol}: {e}")

async def auto_loop(app: Application):
    if not CHAT_ID:
        return
    await asyncio.sleep(10)
    while True:
        for symbol in PAIRS:
            try:
                res = analyze(symbol)
                if res and ('⭐⭐⭐' in res['stars']) and ('تجاوز' not in res['action']):
                    await app.bot.send_message(chat_id=CHAT_ID, text=fmt(res))
            except Exception as e:
                logging.exception(e)
        await asyncio.sleep(INTERVAL_SECONDS)

async def post_init(app: Application):
    app.create_task(auto_loop(app))

if __name__ == '__main__':
    if not BOT_TOKEN:
        raise RuntimeError('ضع BOT_TOKEN في متغيرات البيئة')
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('help', help_cmd))
    app.add_handler(CommandHandler('pairs', pairs_cmd))
    app.add_handler(CommandHandler('scan', scan))
    app.run_polling()
