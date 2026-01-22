"""
╔══════════════════════════════════════════════════════════════╗
║  MiniMartingale Pro Bot - نظام إدارة التداول الاحترافي      ║
║  Telegram Bot with Advanced Features                        ║
║  Made with ❤️ for Amir from Egypt                           ║
╚══════════════════════════════════════════════════════════════╝

Features:
- ✅ Bilingual (Arabic/English)
- 📊 Session Management
- 🎯 Daily Goals & Target Trades
- 📈 Advanced Statistics
- 📅 Calendar & History
- 💾 CSV Export
- ⚙️ Customizable Settings
- 🔔 Smart Notifications
- ↩️ Undo Function

Author: Claude
Version: 2.0 Pro
"""

import logging
import json
import csv
import io
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict, field
from pathlib import Path
from enum import Enum

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════

BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # ضع التوكن هنا

# Data directory
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
USER_DATA_FILE = DATA_DIR / "users_data.json"
BACKUP_DIR = DATA_DIR / "backups"
BACKUP_DIR.mkdir(exist_ok=True)

# Conversation states
(WAITING_BALANCE, WAITING_GOAL, WAITING_TARGET_TRADES, 
WAITING_PAYOUT, WAITING_RISK, WAITING_MAX_DOUBLINGS,
WAITING_MULTIPLIER) = range(7)

# ═══════════════════════════════════════════════════════════════
# TRANSLATIONS - الترجمات
# ═══════════════════════════════════════════════════════════════

TRANSLATIONS = {
    "en": {
        # Welcome & Help
        "welcome": "👋 *Welcome to MiniMartingale Pro!*\n\n"
                   "🎯 Professional trading management system\n"
                   "💰 Current Balance: ${balance}\n"
                   "🌍 Language: English\n\n"
                   "Use /help to see all commands.\n"
                   "Change language: /language",
        
        "help": "📚 *MiniMartingale Pro - Commands*\n\n"
                "🏁 *Getting Started:*\n"
                "/start - Start the bot\n"
                "/help - Show this help\n"
                "/language - Change language\n\n"
                "💰 *Account Management:*\n"
                "/setbalance - Set starting balance\n"
                "/balance - View current balance\n"
                "/setgoal - Set daily profit goal\n"
                "/settrades - Set daily target trades\n\n"
                "🎮 *Trading:*\n"
                "/session - Start/End session\n"
                "/trade - Record a trade\n"
                "/nextstake - Show next stake\n"
                "/undo - Undo last trade\n\n"
                "📊 *Statistics & Reports:*\n"
                "/stats - Detailed statistics\n"
                "/calendar - Last 7 days summary\n"
                "/history - Trade history\n"
                "/sessions - All sessions list\n\n"
                "💾 *Data Management:*\n"
                "/export - Export to CSV\n"
                "/backup - Create backup\n"
                "/reset - Reset all data\n\n"
                "⚙️ *Settings:*\n"
                "/settings - Customize bot settings",
        
        # Balance
        "balance_display": "💰 *Account Summary*\n\n"
                          "Current Balance: *${balance}*\n"
                          "Starting Balance: ${starting}\n"
                          "Total P/L: {profit_sign}${profit} ({percent}%)\n\n"
                          "⚙️ *Settings:*\n"
                          "• Base Risk: {risk}%\n"
                          "• Payout: {payout}%\n"
                          "• Max Doublings: {max_doublings}\n"
                          "• Multiplier: ×{multiplier}\n\n"
                          "🎯 *Daily Goal:* ${goal}\n"
                          "🎲 *Target Trades:* {target}",
        
        # Session
        "session_started": "🟢 *Session Started!*\n\n"
                          "Session ID: #{session_id}\n"
                          "Start Time: {time}\n"
                          "Balance: ${balance}\n\n"
                          "Good luck! 🍀",
        
        "session_ended": "🔴 *Session Ended*\n\n"
                        "Session ID: #{session_id}\n"
                        "Duration: {duration}\n"
                        "Trades: {trades}\n"
                        "Profit/Loss: {sign}${profit}\n"
                        "Max Consecutive Losses: {max_losses}\n\n"
                        "{result_emoji} {result_text}",
        
        "no_active_session": "⚠️ No active session!\n\nUse /session to start trading.",
        
        "session_exists": "⚠️ You already have an active session!\n\n"
                         "End current session first with /session",
        
        # Trade
        "trade_prompt": "📊 *Record Trade*\n\n"
                       "Current Balance: ${balance}\n"
                       "Next Stake: *${stake}*\n"
                       "Consecutive Losses: {losses}\n\n"
                       "Select result:",
        
        "trade_win": "✅ *TRADE WON!*\n\n"
                    "Stake: ${stake}\n"
                    "Profit: +${profit}\n"
                    "New Balance: *${balance}*\n\n"
                    "📊 Session Progress:\n"
                    "{trade_boxes}\n\n"
                    "🎯 Daily Progress:\n"
                    "• Goal: ${daily_profit}/${goal}\n"
                    "• Trades: {daily_trades}/{target}\n\n"
                    "Next Stake: ${next_stake}\n"
                    "Losses Reset: 0 ✓",
        
        "trade_loss": "❌ *Trade Lost*\n\n"
                     "Stake: ${stake}\n"
                     "Loss: -${loss}\n"
                     "New Balance: *${balance}*\n\n"
                     "📊 Session Progress:\n"
                     "{trade_boxes}\n\n"
                     "⚠️ Consecutive Losses: *{losses}*\n"
                     "Next Stake: ${next_stake}\n\n"
                     "{warning}",
        
        "max_doublings_reached": "🛑 *MAX DOUBLINGS REACHED!*\n\n"
                                "You've reached {max} consecutive losses.\n"
                                "Next stake reset to base amount.\n\n"
                                "Consider ending session!",
        
        "goal_reached": "🎯 *DAILY GOAL REACHED!*\n\n"
                       "Target: ${goal}\n"
                       "Achieved: ${profit}\n\n"
                       "🌟 Congratulations! Take a break or continue trading.",
        
        "target_trades_reached": "✅ *TARGET TRADES REACHED!*\n\n"
                                "Target: {target} trades\n"
                                "Completed: {trades} trades\n\n"
                                "Great job! 💪",
        
        # Next Stake
        "next_stake_info": "📈 *Next Trade Information*\n\n"
                          "Recommended Stake: *${stake}*\n"
                          "Current Balance: ${balance}\n"
                          "Consecutive Losses: {losses}/{max}\n"
                          "Strategy: {strategy}\n\n"
                          "💡 {advice}",
        
        # Statistics
        "stats_display": "📊 *Trading Statistics*\n\n"
                        "📅 *Today:*\n"
                        "Trades: {today_trades} (W:{today_wins} L:{today_losses})\n"
                        "Profit: {today_sign}${today_profit}\n"
                        "Win Rate: {today_wr}%\n\n"
                        "📆 *This Month:*\n"
                        "Trades: {month_trades} (W:{month_wins} L:{month_losses})\n"
                        "Profit: {month_sign}${month_profit}\n"
                        "Win Rate: {month_wr}%\n\n"
                        "📈 *All Time:*\n"
                        "Total Trades: {total_trades}\n"
                        "Best Session: +${best_session}\n"
                        "Worst Session: -${worst_session}\n"
                        "Win Rate: {total_wr}%\n"
                        "Avg Profit/Trade: ${avg_profit}",
        
        # Calendar
        "calendar_display": "📅 *Last 7 Days Calendar*\n\n"
                           "{calendar}\n\n"
                           "Legend: 🟩 Profit | 🟥 Loss | ⚪ No trades",
        
        # History
        "history_header": "📜 *Trade History*\n\n",
        "no_history": "📭 No trades recorded yet.",
        
        # Sessions List
        "sessions_list": "📋 *All Sessions*\n\n",
        "no_sessions": "📭 No sessions recorded yet.",
        
        # Settings
        "settings_menu": "⚙️ *Bot Settings*\n\n"
                        "Current Configuration:\n"
                        "• Base Risk: {risk}%\n"
                        "• Payout: {payout}%\n"
                        "• Max Doublings: {max_doublings}\n"
                        "• Multiplier: ×{multiplier}\n\n"
                        "Select setting to change:",
        
        # Export
        "export_success": "✅ *Data Exported Successfully!*\n\n"
                         "File: trading_data.csv\n"
                         "Total Records: {records}\n\n"
                         "Download your file below ⬇️",
        
        # Backup
        "backup_success": "✅ *Backup Created Successfully!*\n\n"
                         "File: backup_{date}.json\n"
                         "Download your backup below ⬇️",
        
        # Undo
        "undo_success": "↩️ *Trade Undone Successfully!*\n\n"
                       "Balance restored: ${balance}\n"
                       "Last trade removed.",
        
        "undo_failed": "❌ Cannot undo!\n\nNo trades to undo.",
        
        # Input prompts
        "enter_balance": "💰 Enter your starting balance (in $):",
        "balance_set": "✅ Balance set to ${amount}",
        
        "enter_goal": "🎯 Enter daily profit goal (in $ or 0 to disable):",
        "goal_set": "✅ Daily goal set to ${amount}",
        
        "enter_target_trades": "🎲 Enter daily target number of trades (or 0 to disable):",
        "target_trades_set": "✅ Target trades set to {amount}",
        
        "enter_payout": "💰 Enter payout percentage (70-95):",
        "payout_set": "✅ Payout set to {percent}%",
        
        "enter_risk": "📊 Enter base risk percentage (0.5-5):",
        "risk_set": "✅ Base risk set to {percent}%",
        
        "enter_max_doublings": "🔢 Enter max doublings (3-10):",
        "max_doublings_set": "✅ Max doublings set to {amount}",
        
        "enter_multiplier": "✖️ Enter doubling multiplier (1.5-3.0):",
        "multiplier_set": "✅ Multiplier set to ×{amount}",
        
        "invalid_number": "❌ Invalid number. Please try again.",
        
        # Reset
        "confirm_reset": "⚠️ *WARNING*\n\n"
                        "This will delete ALL your data:\n"
                        "• Balance\n"
                        "• All sessions\n"
                        "• Trade history\n"
                        "• Statistics\n\n"
                        "This action cannot be undone!\n\n"
                        "Are you sure?",
        
        "reset_success": "✅ All data has been reset.",
        "reset_cancelled": "❌ Reset cancelled.",
        
        # Language
        "language_changed": "✅ Language changed to English",
        
        # Errors
        "insufficient_balance": "❌ Insufficient balance!\n\n"
                               "Required: ${required}\n"
                               "Available: ${available}",
        
        "error_occurred": "❌ An error occurred. Please try again.",
        
        # Strategy advice
        "advice_base": "Trading with base risk percentage.",
        "advice_doubling": "Doubling strategy active. Be cautious!",
        "advice_high_risk": "⚠️ High risk! Consider ending session.",
        "advice_max_reached": "🛑 Maximum doublings reached!",
        
        # Buttons
        "btn_win": "✅ Win",
        "btn_loss": "❌ Loss",
        "btn_start_session": "▶️ Start Session",
        "btn_end_session": "⏹️ End Session",
        "btn_yes": "✅ Yes",
        "btn_no": "❌ No",
        "btn_back": "◀️ Back",
        "btn_close": "❌ Close",
        "btn_change_risk": "📊 Base Risk",
        "btn_change_payout": "💰 Payout",
        "btn_change_max": "🔢 Max Doublings",
        "btn_change_mult": "✖️ Multiplier",
    },
    
    "ar": {
        # الترحيب والمساعدة
        "welcome": "👋 *مرحباً بك في MiniMartingale Pro!*\n\n"
                   "🎯 نظام احترافي لإدارة التداول\n"
                   "💰 الرصيد الحالي: ${balance}\n"
                   "🌍 اللغة: العربية\n\n"
                   "استخدم /help لرؤية جميع الأوامر.\n"
                   "تغيير اللغة: /language",
        
        "help": "📚 *MiniMartingale Pro - الأوامر*\n\n"
                "🏁 *البدء:*\n"
                "/start - بدء البوت\n"
                "/help - عرض المساعدة\n"
                "/language - تغيير اللغة\n\n"
                "💰 *إدارة الحساب:*\n"
                "/setbalance - تعيين الرصيد\n"
                "/balance - عرض الرصيد الحالي\n"
                "/setgoal - تعيين هدف يومي\n"
                "/settrades - تعيين عدد الصفقات المستهدف\n\n"
                "🎮 *التداول:*\n"
                "/session - بدء/إنهاء جلسة\n"
                "/trade - تسجيل صفقة\n"
                "/nextstake - عرض الصفقة القادمة\n"
                "/undo - التراجع عن آخر صفقة\n\n"
                "📊 *الإحصائيات والتقارير:*\n"
                "/stats - إحصائيات مفصلة\n"
                "/calendar - ملخص آخر 7 أيام\n"
                "/history - سجل الصفقات\n"
                "/sessions - قائمة كل الجلسات\n\n"
                "💾 *إدارة البيانات:*\n"
                "/export - تصدير إلى CSV\n"
                "/backup - إنشاء نسخة احتياطية\n"
                "/reset - إعادة تعيين البيانات\n\n"
                "⚙️ *الإعدادات:*\n"
                "/settings - تخصيص إعدادات البوت",
        
        # الرصيد
        "balance_display": "💰 *ملخص الحساب*\n\n"
                          "الرصيد الحالي: *${balance}*\n"
                          "الرصيد الابتدائي: ${starting}\n"
                          "إجمالي الربح/الخسارة: {profit_sign}${profit} ({percent}%)\n\n"
                          "⚙️ *الإعدادات:*\n"
                          "• المخاطرة الأساسية: {risk}%\n"
                          "• نسبة الأرباح: {payout}%\n"
                          "• الحد الأقصى للمضاعفات: {max_doublings}\n"
                          "• معامل المضاعفة: ×{multiplier}\n\n"
                          "🎯 *الهدف اليومي:* ${goal}\n"
                          "🎲 *الصفقات المستهدفة:* {target}",
        
        # الجلسة
        "session_started": "🟢 *بدأت الجلسة!*\n\n"
                          "رقم الجلسة: #{session_id}\n"
                          "وقت البدء: {time}\n"
                          "الرصيد: ${balance}\n\n"
                          "حظاً موفقاً! 🍀",
        
        "session_ended": "🔴 *انتهت الجلسة*\n\n"
                        "رقم الجلسة: #{session_id}\n"
                        "المدة: {duration}\n"
                        "الصفقات: {trades}\n"
                        "الربح/الخسارة: {sign}${profit}\n"
                        "أقصى خسائر متتالية: {max_losses}\n\n"
                        "{result_emoji} {result_text}",
        
        "no_active_session": "⚠️ لا توجد جلسة نشطة!\n\nاستخدم /session لبدء التداول.",
        
        "session_exists": "⚠️ لديك جلسة نشطة بالفعل!\n\n"
                         "أنهِ الجلسة الحالية أولاً باستخدام /session",
        
        # الصفقة
        "trade_prompt": "📊 *تسجيل صفقة*\n\n"
                       "الرصيد الحالي: ${balance}\n"
                       "الصفقة القادمة: *${stake}*\n"
                       "الخسائر المتتالية: {losses}\n\n"
                       "اختر النتيجة:",
        
        "trade_win": "✅ *ربحت الصفقة!*\n\n"
                    "قيمة الصفقة: ${stake}\n"
                    "الربح: +${profit}\n"
                    "الرصيد الجديد: *${balance}*\n\n"
                    "📊 تقدم الجلسة:\n"
                    "{trade_boxes}\n\n"
                    "🎯 التقدم اليومي:\n"
                    "• الهدف: ${daily_profit}/${goal}\n"
                    "• الصفقات: {daily_trades}/{target}\n\n"
                    "الصفقة القادمة: ${next_stake}\n"
                    "تمت إعادة تعيين الخسائر: 0 ✓",
        
        "trade_loss": "❌ *خسرت الصفقة*\n\n"
                     "قيمة الصفقة: ${stake}\n"
                     "الخسارة: -${loss}\n"
                     "الرصيد الجديد: *${balance}*\n\n"
                     "📊 تقدم الجلسة:\n"
                     "{trade_boxes}\n\n"
                     "⚠️ الخسائر المتتالية: *{losses}*\n"
                     "الصفقة القادمة: ${next_stake}\n\n"
                     "{warning}",
        
        "max_doublings_reached": "🛑 *تم الوصول للحد الأقصى!*\n\n"
                                "وصلت إلى {max} خسائر متتالية.\n"
                                "تمت إعادة تعيين الصفقة التالية للمبلغ الأساسي.\n\n"
                                "فكر في إنهاء الجلسة!",
        
        "goal_reached": "🎯 *تم الوصول للهدف اليومي!*\n\n"
                       "الهدف: ${goal}\n"
                       "المحقق: ${profit}\n\n"
                       "🌟 مبروك! خذ استراحة أو واصل التداول.",
        
        "target_trades_reached": "✅ *تم الوصول لعدد الصفقات المستهدف!*\n\n"
                                "الهدف: {target} صفقة\n"
                                "المنجز: {trades} صفقة\n\n"
                                "عمل رائع! 💪",
        
        # الصفقة القادمة
        "next_stake_info": "📈 *معلومات الصفقة القادمة*\n\n"
                          "الصفقة الموصى بها: *${stake}*\n"
                          "الرصيد الحالي: ${balance}\n"
                          "الخسائر المتتالية: {losses}/{max}\n"
                          "الاستراتيجية: {strategy}\n\n"
                          "💡 {advice}",
        
        # الإحصائيات
        "stats_display": "📊 *إحصائيات التداول*\n\n"
                        "📅 *اليوم:*\n"
                        "الصفقات: {today_trades} (ر:{today_wins} خ:{today_losses})\n"
                        "الربح: {today_sign}${today_profit}\n"
                        "معدل الربح: {today_wr}%\n\n"
                        "📆 *هذا الشهر:*\n"
                        "الصفقات: {month_trades} (ر:{month_wins} خ:{month_losses})\n"
                        "الربح: {month_sign}${month_profit}\n"
                        "معدل الربح: {month_wr}%\n\n"
                        "📈 *إجمالي:*\n"
                        "إجمالي الصفقات: {total_trades}\n"
                        "أفضل جلسة: +${best_session}\n"
                        "أسوأ جلسة: -${worst_session}\n"
                        "معدل الربح: {total_wr}%\n"
                        "متوسط الربح/صفقة: ${avg_profit}",
        
        # التقويم
        "calendar_display": "📅 *تقويم آخر 7 أيام*\n\n"
                           "{calendar}\n\n"
                           "المفتاح: 🟩 ربح | 🟥 خسارة | ⚪ لا صفقات",
        
        # السجل
        "history_header": "📜 *سجل الصفقات*\n\n",
        "no_history": "📭 لا يوجد سجل صفقات بعد.",
        
        # قائمة الجلسات
        "sessions_list": "📋 *كل الجلسات*\n\n",
        "no_sessions": "📭 لا توجد جلسات مسجلة بعد.",
        
        # الإعدادات
        "settings_menu": "⚙️ *إعدادات البوت*\n\n"
                        "الإعدادات الحالية:\n"
                        "• المخاطرة الأساسية: {risk}%\n"
                        "• نسبة الأرباح: {payout}%\n"
                        "• الحد الأقصى للمضاعفات: {max_doublings}\n"
                        "• معامل المضاعفة: ×{multiplier}\n\n"
                        "اختر الإعداد لتغييره:",
        
        # التصدير
        "export_success": "✅ *تم تصدير البيانات بنجاح!*\n\n"
                         "الملف: trading_data.csv\n"
                         "إجمالي 