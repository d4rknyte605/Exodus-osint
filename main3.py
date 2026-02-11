import telebot
import requests
import time
import json
import os
import csv
import io
import threading
from datetime import datetime
import re
import hashlib
from telebot import types
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask, request, jsonify

# Firebase imports
try:
    import firebase_admin
    from firebase_admin import credentials, db
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False
    print("⚠️ Firebase Admin SDK not installed. Run: pip install firebase-admin")

# ===== CONFIGURATION =====
BOT_TOKEN = "8122396092:AAF3mqKpgY4TMUaxXiRpkH7kA9KD5cCLrpU"
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

BOT_USERNAME = "Exodus_osint_bot"
DEFAULT_ADMIN = 6831272320
DEVELOPER_USERNAME = "@D4RkNYTEAdmin"
DEVELOPER_FOOTER = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>🔍 Powered by Darknyte Exodus & Team</b>
<b>📞 Contact: {DEVELOPER_USERNAME}</b>
"""

# ===== WEBSITE URL - CHANGE THIS TO YOUR INFINITYFREE URL =====
WEBSITE_URL = "https://exodus-osint.infinityfreeapp.com"  # ← CHANGE THIS!

# ===== NEW API ENDPOINTS =====
AADHAAR_API_URL = "https://api.b77bf911.workers.dev/aadhaar?id="
PAN_API_URL = "https://api.b77bf911.workers.dev/pan?num="
GST_API_URL = "https://api.b77bf911.workers.dev/gst?num="
IFSC_API_URL = "https://api.b77bf911.workers.dev/ifsc?code="
BIN_API_URL = "https://api.b77bf911.workers.dev/bin?bin="
DOMAIN_API_URL = "https://api.b77bf911.workers.dev/whois?domain="

# ===== NEW NUMBER INFO API =====
NUMBER_INFO_API = "https://num-free.vercel.app/?key=FreeLOL&number={}"

# ===== CHANNELS TO JOIN =====
REQUIRED_CHANNELS = [
    {"name": "Access_Allowed", "url": "https://t.me/Access_Allowed", "icon": "🔓", "username": "Access_Allowed"},
    {"name": "darknyteexodus", "url": "https://t.me/darknyteexodus", "icon": "🌑", "username": "darknyteexodus"},
    {"name": "exodus_inventory", "url": "https://t.me/exodus_inventory", "icon": "📦", "username": "exodus_inventory"}
]

# ===== API ENDPOINTS (Updated with new Number API) =====
API_ENDPOINTS = {
    # OLD TOOLS (14)
    "number": NUMBER_INFO_API,  # ← UPDATED!
    "vehicle": "https://new-vehicle-api-eosin.vercel.app/vehicle?rc={}",
    "bin": "https://lookup.binlist.net/{}",
    "ip": "http://ip-api.com/json/{}",
    "github": "https://abbas-apis.vercel.app/api/github?username={}",
    "email": "https://abbas-apis.vercel.app/api/email?mail={}",
    "ifsc": "https://abbas-apis.vercel.app/api/ifsc?ifsc={}",
    "pan": "https://abbas-apis.vercel.app/api/pan?pan={}",
    "ff_info": "https://abbas-apis.vercel.app/api/ff-info?uid={}",
    "ff_ban": "https://abbas-apis.vercel.app/api/ff-ban?uid={}",
    "number_to_family": "https://source-code-api.vercel.app/?num={}",
    "number_to_owner": "https://number-to-owner.vercel.app/info?name={}",
    "fampay": "https://fampay-2-number.vercel.app/get-number?id={}",
    
    # NEW TOOLS (6)
    "aadhaar": AADHAAR_API_URL + "{}",
    "new_pan": PAN_API_URL + "{}",
    "gst": GST_API_URL + "{}",
    "new_ifsc": IFSC_API_URL + "{}",
    "new_bin": BIN_API_URL + "{}",
    "domain": DOMAIN_API_URL + "{}"
}

# ===== FLASK WEBHOOK FOR CREDITS =====
app = Flask(__name__)

@app.route('/add_credits', methods=['POST'])
def add_credits():
    try:
        data = request.json
        user_id = str(data['user_id'])
        amount = int(data['amount'])
        
        db.add_credits(user_id, amount)
        db.add_ad_watch(user_id)
        new_balance = db.get_user_credits(user_id)
        
        print(f"💰 Adsterra: +{amount} credits for user {user_id}")
        
        return jsonify({
            "success": True,
            "new_balance": new_balance
        })
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"success": False, "error": str(e)})

def run_flask():
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)

threading.Thread(target=run_flask, daemon=True).start()

# ===== FIREBASE DATABASE MANAGER (COMPLETELY INTACT) =====
class FirebaseDatabase:
    def __init__(self):
        self.txt_file = "infobot.txt"
        self.firebase_initialized = False
        self.setup_firebase()
    
    def setup_firebase(self):
        """Initialize Firebase connection"""
        if not FIREBASE_AVAILABLE:
            print("❌ Firebase not available. Please install: pip install firebase-admin")
            return
        
        try:
            service_account_path = "firebase_service_account.json"
            config_path = "firebase_config.json"
            
            if os.path.exists(service_account_path):
                cred = credentials.Certificate(service_account_path)
                with open(config_path, 'r') as f:
                    config = json.load(f)
                
                firebase_admin.initialize_app(cred, {
                    'databaseURL': config['databaseURL']
                })
                print("✅ Firebase initialized with service account key")
                self.firebase_initialized = True
            else:
                print("⚠️ Service account key not found!")
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                    firebase_admin.initialize_app(options={
                        'databaseURL': config['databaseURL']
                    })
                    print("⚠️ Firebase initialized with limited access")
                    self.firebase_initialized = True
                except Exception as e:
                    print(f"❌ Firebase initialization failed: {e}")
                    return
            
            self.users_ref = db.reference('users')
            self.admins_ref = db.reference('admins')
            self.add_default_admin()
            self.migrate_from_txt()
            print("✅ Firebase database setup complete!")
            
        except Exception as e:
            print(f"❌ Firebase setup error: {e}")
            self.firebase_initialized = False
    
    def add_default_admin(self):
        try:
            admin_data = {
                'username': 'D4RkNYTEAdmin',
                'added_by': DEFAULT_ADMIN,
                'added_date': time.time()
            }
            self.admins_ref.child(str(DEFAULT_ADMIN)).set(admin_data)
        except Exception as e:
            print(f"Error adding default admin: {e}")
    
    def migrate_from_txt(self):
        if not os.path.exists(self.txt_file):
            print("ℹ️ No infobot.txt found, skipping migration")
            return
        
        try:
            existing_users = self.users_ref.get()
            if existing_users and len(existing_users) > 0:
                print(f"ℹ️ Firebase already has {len(existing_users)} users, skipping migration")
                return
            
            with open(self.txt_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            migrated = 0
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                parts = line.split('|')
                if len(parts) == 10:
                    try:
                        user_id = parts[0]
                        user_data = {
                            'username': parts[1],
                            'name': parts[2],
                            'joined': float(parts[3]),
                            'last_seen': float(parts[4]),
                            'credits': int(parts[5]),
                            'referrals': int(parts[6]),
                            'api_uses': int(parts[7]),
                            'referred_by': parts[8],
                            'banned': int(parts[9]),
                            'total_ads': 0,
                            'last_ad_time': 0
                        }
                        self.users_ref.child(user_id).set(user_data)
                        migrated += 1
                    except Exception as e:
                        print(f"Error migrating user {parts[0]}: {e}")
                        continue
            
            print(f"✅ Migrated {migrated} users from infobot.txt to Firebase")
            backup_file = f"infobot_backup_{int(time.time())}.txt"
            os.rename(self.txt_file, backup_file)
            print(f"✅ Original file backed up as: {backup_file}")
            
        except Exception as e:
            print(f"❌ Migration error: {e}")
    
    def get_user(self, user_id):
        try:
            user_data = self.users_ref.child(str(user_id)).get()
            if user_data:
                user_data['user_id'] = str(user_id)
                return user_data
            return None
        except Exception as e:
            print(f"Error getting user: {e}")
            return None
    
    def user_exists(self, user_id):
        return self.get_user(user_id) is not None
    
    def add_user_to_txt(self, user_id, username, name, referrer="N/A"):
        try:
            timestamp = time.time()
            user_data = {
                'username': username,
                'name': name,
                'joined': timestamp,
                'last_seen': timestamp,
                'credits': 20,
                'referrals': 0,
                'api_uses': 0,
                'referred_by': referrer,
                'banned': 0,
                'total_ads': 0,
                'last_ad_time': 0
            }
            self.users_ref.child(str(user_id)).set(user_data)
            print(f"✅ Added new user {user_id} to Firebase")
            return True
        except Exception as e:
            print(f"Error adding user: {e}")
            return False
    
    def update_user_in_txt(self, user_id, field, value):
        try:
            self.users_ref.child(str(user_id)).child(field).set(value)
        except Exception as e:
            print(f"Error updating user: {e}")
    
    def get_user_credits(self, user_id):
        user = self.get_user(user_id)
        return user['credits'] if user else 0
    
    def deduct_credits(self, user_id, amount=1):
        current = self.get_user_credits(user_id)
        if current >= amount:
            self.update_user_in_txt(user_id, "credits", current - amount)
            return True
        return False
    
    def add_credits(self, user_id, amount):
        current = self.get_user_credits(user_id)
        self.update_user_in_txt(user_id, "credits", current + amount)
    
    def add_api_usage(self, user_id):
        user = self.get_user(user_id)
        if user:
            new_count = user['api_uses'] + 1
            self.update_user_in_txt(user_id, "api_uses", new_count)
    
    def update_last_seen(self, user_id):
        self.update_user_in_txt(user_id, "last_seen", time.time())
    
    def add_referral(self, user_id):
        user = self.get_user(user_id)
        if user:
            new_count = user['referrals'] + 1
            self.update_user_in_txt(user_id, "referrals", new_count)
            self.add_credits(user_id, 10)
    
    def add_ad_watch(self, user_id):
        user = self.get_user(user_id)
        if user:
            total_ads = user.get('total_ads', 0) + 1
            self.update_user_in_txt(user_id, "total_ads", total_ads)
            self.update_user_in_txt(user_id, "last_ad_time", time.time())
    
    def is_banned(self, user_id):
        user = self.get_user(user_id)
        return user['banned'] == 1 if user else False
    
    def ban_user(self, user_id):
        self.update_user_in_txt(user_id, "banned", 1)
    
    def unban_user(self, user_id):
        self.update_user_in_txt(user_id, "banned", 0)
    
    def get_all_users(self):
        try:
            users_dict = self.users_ref.get()
            if not users_dict:
                return []
            
            users_list = []
            for user_id, user_data in users_dict.items():
                users_list.append((
                    user_id,
                    user_data.get('username', 'N/A'),
                    user_data.get('name', 'User'),
                    user_data.get('joined', 0),
                    user_data.get('last_seen', 0),
                    user_data.get('credits', 0),
                    user_data.get('referrals', 0),
                    user_data.get('api_uses', 0),
                    user_data.get('referred_by', 'N/A'),
                    user_data.get('banned', 0)
                ))
            
            users_list.sort(key=lambda x: x[3], reverse=True)
            return users_list
        except Exception as e:
            print(f"Error getting all users: {e}")
            return []
    
    def get_total_users(self):
        try:
            users = self.users_ref.get()
            return len(users) if users else 0
        except Exception as e:
            print(f"Error getting total users: {e}")
            return 0
    
    def get_total_credits(self):
        try:
            users = self.users_ref.get()
            if not users:
                return 0
            total = sum(user.get('credits', 0) for user in users.values())
            return total
        except Exception as e:
            print(f"Error getting total credits: {e}")
            return 0
    
    def is_admin(self, user_id):
        try:
            admin_data = self.admins_ref.child(str(user_id)).get()
            return admin_data is not None
        except Exception as e:
            print(f"Error checking admin: {e}")
            return False
    
    def sync_db_to_txt(self):
        try:
            users = self.get_all_users()
            backup_file = f"firebase_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            
            with open(backup_file, 'w', encoding='utf-8') as f:
                f.write("# Firebase Backup - Exodus Bot Users Database\n")
                f.write("# Format: user_id|username|name|joined|last_seen|credits|referrals|api_uses|referred_by|banned\n\n")
                
                for user in users:
                    line = '|'.join(str(x) for x in user)
                    f.write(line + '\n')
            
            print(f"✅ Firebase backup saved: {backup_file}")
        except Exception as e:
            print(f"Error creating backup: {e}")

# Initialize database
db = FirebaseDatabase()

# ===== UTILITY FUNCTIONS =====
def add_footer(text, user_id=None):
    footer = DEVELOPER_FOOTER
    if user_id:
        credits = db.get_user_credits(user_id)
        footer += f"\n<code>💰 Credits: {credits}</code>"
    return text + footer

def check_channel_join(user_id):
    not_joined = []
    for channel in REQUIRED_CHANNELS:
        try:
            chat_member = bot.get_chat_member("@" + channel["username"], user_id)
            if chat_member.status not in ["member", "administrator", "creator"]:
                not_joined.append(channel)
        except:
            not_joined.append(channel)
    return not_joined

def animated_loading(chat_id, text="Processing"):
    msg = bot.send_message(chat_id, f"{text} 🔄")
    dots = ["🔘", "🔵", "⚪", "🔵", "🔘"]
    for dot in dots:
        try:
            bot.edit_message_text(f"{text} {dot}", chat_id, msg.message_id)
            time.sleep(0.2)
        except:
            pass
    return msg

def generate_referral_link(user_id):
    return f"https://t.me/{BOT_USERNAME}?start={user_id}"

# ===== MENU SYSTEM (UPDATED with Watch Ad button) =====
def get_main_menu():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
    
    keyboard.row("📱 Number Info", "🚗 Vehicle Info", "💳 BIN Checker")
    keyboard.row("🌐 IP Lookup", "👤 Username Search", "📧 Email Lookup")
    keyboard.row("🏦 IFSC Checker", "🆔 PAN Card", "🎮 FF Info")
    keyboard.row("🎮 FF Ban Check", "💻 GitHub", "👨‍👩‍👧‍👦 Num to Family")
    keyboard.row("👤 Num to Owner", "🏦 FamPay", "📊 Dashboard")
    keyboard.row("🆔 Aadhaar Info", "📋 PAN Info", "🏢 GST Info")
    keyboard.row("🏦 IFSC Lookup", "💳 BIN Lookup", "🌐 Domain Info")
    keyboard.row("📺 Watch 30s Ad", "👥 Referrals", "ℹ️ Help")
    
    return keyboard

def get_admin_menu():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    keyboard.row("📊 Admin Stats", "👤 All Users", "💰 Add Credits", "🎁 Bulk Credits")
    keyboard.row("⛔ Ban User", "✅ Unban User", "📢 Broadcast", "📥 Export Data")
    keyboard.row("🔙 Main Menu")
    return keyboard

# ===== START COMMAND =====
@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = str(message.from_user.id)
    
    if db.is_banned(user_id):
        bot.send_message(message.chat.id, add_footer("🚫 You are banned from using this bot.", user_id))
        return
    
    not_joined = check_channel_join(message.from_user.id)
    if not_joined:
        keyboard = InlineKeyboardMarkup()
        for channel in REQUIRED_CHANNELS:
            keyboard.add(InlineKeyboardButton(f"{channel['icon']} {channel['name']}", url=channel['url']))
        keyboard.add(InlineKeyboardButton("✅ Verify Join", callback_data="verify_join"))
        
        text = "<b>🔐 VERIFICATION REQUIRED</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n"
        text += "⚠️ <b>Join our channels to access the bot!</b>\n\n"
        
        for channel in REQUIRED_CHANNELS:
            status = "❌" if channel in not_joined else "✅"
            text += f"{status} {channel['icon']} <b>{channel['name']}</b>\n"
        
        text += "\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n1. Join ALL channels above\n2. Click '✅ Verify Join'"
        bot.send_message(message.chat.id, add_footer(text), reply_markup=keyboard, disable_web_page_preview=True)
        return
    
    args = message.text.split()
    referrer_id = args[1] if len(args) > 1 else None
    
    if not db.user_exists(user_id):
        username = message.from_user.username or "N/A"
        name = message.from_user.first_name or "User"
        
        db.add_user_to_txt(user_id, username, name, referrer_id or "N/A")
        
        if referrer_id and referrer_id != user_id and db.user_exists(referrer_id):
            db.add_referral(referrer_id)
            try:
                ref_data = db.get_user(referrer_id)
                bot.send_message(int(referrer_id), f"""
🎉 <b>NEW REFERRAL!</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
👤 User joined via your link
💰 You got: <code>10 credits</code>
📊 Total referrals: <code>{ref_data['referrals']}</code>
                """)
            except:
                pass
    else:
        db.update_last_seen(user_id)
    
    user_data = db.get_user(user_id)
    credits = user_data['credits']
    referrals = user_data['referrals']
    total_ads = user_data.get('total_ads', 0)
    referral_link = generate_referral_link(user_id)
    
    text = f"""
<b>🔥 EXODUS OSINT BOT</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
👤 <b>Welcome {message.from_user.first_name}!</b>
✅ <b>Status:</b> <code>VERIFIED</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>💰 WELCOME BONUS:</b>
<code>🎉 You have: {credits} FREE Credits!</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📊 YOUR STATS:</b>
<b>Credits:</b> <code>{credits}</code>
<b>Referrals:</b> <code>{referrals}</code>
<b>API Uses:</b> <code>{user_data['api_uses']}</code>
<b>📺 Ads Watched:</b> <code>{total_ads}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>🔗 REFERRAL SYSTEM:</b>
<code>• Share your link below</code>
<code>• Each join = 10 Credits</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📎 YOUR REFERRAL LINK:</b>
<code>{referral_link}</code>
"""
    
    if db.is_admin(message.from_user.id):
        text += "\n\n<b>👑 ADMIN ACCESS:</b> Use /admin for admin panel"
    
    bot.send_message(message.chat.id, add_footer(text, user_id), reply_markup=get_main_menu(), disable_web_page_preview=True)

# ===== CALLBACK HANDLER =====
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    if call.data == "verify_join":
        not_joined = check_channel_join(call.from_user.id)
        if not_joined:
            bot.answer_callback_query(call.id, "❌ Please join all channels first!", show_alert=True)
        else:
            bot.answer_callback_query(call.id, "✅ Verification successful!")
            bot.delete_message(call.message.chat.id, call.message.message_id)
            message = types.Message(message_id=call.message.message_id, 
                                  from_user=call.from_user, 
                                  date=call.message.date, 
                                  chat=call.message.chat, 
                                  content_type='text',
                                  json_string='{}')
            message.text = "/start"
            start_command(message)

# ===== NUMBER INFO HANDLER (UPDATED with new API) =====
@bot.message_handler(func=lambda m: m.text == "📱 Number Info")
def number_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<i>Get more credits by watching ads or referring friends!</i>
        """, user_id))
        return
    
    msg = bot.send_message(message.chat.id, add_footer(
        "📱 <b>Enter phone number with country code:</b>\n"
        "<i>Example: +919876543210 or 7045024074</i>\n\n"
        "⚠️ <b>Send only numbers, no spaces or symbols</b>", 
        user_id))
    bot.register_next_step_handler(msg, process_number_info)

def process_number_info(message):
    user_id = str(message.from_user.id)
    loading = animated_loading(message.chat.id, "📱 Fetching Number Info")
    
    try:
        number = message.text.strip().replace(" ", "").replace("-", "").replace("+", "")
        
        if not number.isdigit() or len(number) < 10 or len(number) > 12:
            bot.delete_message(message.chat.id, loading.message_id)
            bot.send_message(message.chat.id, add_footer(
                "❌ <b>INVALID NUMBER</b>\n"
                "<code>━━━━━━━━━━━━━━━━━━━━</code>\n"
                "Please send a valid phone number.\n"
                "<i>Example: 7045024074 or 919876543210</i>\n\n"
                "✅ 1 credit has been refunded",
                user_id
            ))
            db.add_credits(user_id, 1)
            return
        
        api_url = f"https://num-free.vercel.app/?key=FreeLOL&number={number}"
        response = requests.get(api_url, timeout=15)
        
        bot.delete_message(message.chat.id, loading.message_id)
        
        if response.status_code == 200:
            try:
                data = response.json()
                
                text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>✅ NUMBER INFO RESULT</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📱 Number:</b> <code>{number}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
"""
                if isinstance(data, dict):
                    for key, value in data.items():
                        if value and str(value).strip():
                            text += f"<b>{key.replace('_', ' ').title()}:</b> <code>{value}</code>\n"
                else:
                    text += f"<b>Response:</b> <code>{data}</code>\n"
                
                db.add_api_usage(user_id)
                
            except Exception as e:
                text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>✅ NUMBER INFO</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Number:</b> <code>{number}</code>
<b>Status:</b> <code>Information retrieved successfully</code>
"""
                db.add_api_usage(user_id)
        else:
            text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>❌ API ERROR</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Status Code:</b> <code>{response.status_code}</code>
<b>Error:</b> Could not retrieve information
<code>━━━━━━━━━━━━━━━━━━━━</code>
<i>1 credit has been refunded</i>
"""
            db.add_credits(user_id, 1)
        
        bot.send_message(message.chat.id, add_footer(text, user_id))
        
    except Exception as e:
        bot.delete_message(message.chat.id, loading.message_id)
        bot.send_message(message.chat.id, add_footer(
            f"❌ <b>ERROR</b>\n<code>{str(e)[:100]}</code>\n\n<i>1 credit refunded</i>",
            user_id
        ))
        db.add_credits(user_id, 1)

# ===== WATCH AD HANDLER (NEW) =====
@bot.message_handler(func=lambda m: m.text == "📺 Watch 30s Ad")
def watch_ad_handler(message):
    user_id = str(message.from_user.id)
    credits = db.get_user_credits(user_id)
    user_data = db.get_user(user_id)
    total_ads = user_data.get('total_ads', 0) if user_data else 0
    
    keyboard = InlineKeyboardMarkup()
    btn = InlineKeyboardButton(
        "🎬 WATCH 30s VIDEO AD & EARN 20 CREDITS",
        url=f"{WEBSITE_URL}/?user_id={user_id}&credits={credits}"
    )
    keyboard.add(btn)
    
    text = f"""
<b>📺 ADSTERRA REWARDED VIDEOS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>💰 Reward:</b> <code>20 CREDITS</code>
<b>⏱️ Duration:</b> <code>30 seconds</code>
<b>🔄 Limit:</b> <code>Unlimited</code>

<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📌 HOW TO EARN:</b>
1️⃣ Click the button below
2️⃣ Watch FULL 30 second video ad
3️⃣ Get INSTANT 20 credits
4️⃣ Repeat anytime!

<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📊 YOUR ADS STATS:</b>
<b>📺 Total Ads Watched:</b> <code>{total_ads}</code>
<b>💰 Credits Earned from Ads:</b> <code>{total_ads * 20}</code>
<b>💳 Current Balance:</b> <code>{credits} credits</code>

<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>🔥 CPM:</b> <code>$8-15 per 1000 views</code>
<b>₿ BTC Withdrawal:</b> <code>$5 minimum</code>
"""
    bot.send_message(message.chat.id, add_footer(text, user_id), reply_markup=keyboard)

# ===== OTHER TOOL HANDLERS (EXACTLY SAME AS ORIGINAL) =====
@bot.message_handler(func=lambda m: m.text == "🚗 Vehicle Info")
def vehicle_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🚗 <b>Enter vehicle RC number:</b>\n<i>Example: MH12AB1234</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "vehicle", "Vehicle Info"))

@bot.message_handler(func=lambda m: m.text == "💳 BIN Checker")
def bin_checker_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("💳 <b>Enter 6-digit BIN:</b>\n<i>Example: 414709</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "bin", "BIN Checker"))

@bot.message_handler(func=lambda m: m.text == "🌐 IP Lookup")
def ip_lookup_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🌐 <b>Enter IP Address:</b>\n<i>Example: 8.8.8.8</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "ip", "IP Lookup"))

@bot.message_handler(func=lambda m: m.text == "👤 Username Search")
def username_search_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("👤 <b>Enter username to search:</b>\n<i>Example: john123</i>", user_id))
    bot.register_next_step_handler(msg, process_username_search)

def process_username_search(message):
    user_id = str(message.from_user.id)
    loading = animated_loading(message.chat.id, "👤 Searching Username")
    try:
        username = message.text.strip()
        social_sites = [
            {"name": "Instagram", "url": f"https://instagram.com/{username}", "icon": "📷"},
            {"name": "Facebook", "url": f"https://facebook.com/{username}", "icon": "📘"},
            {"name": "Twitter", "url": f"https://twitter.com/{username}", "icon": "🐦"},
            {"name": "YouTube", "url": f"https://youtube.com/{username}", "icon": "📺"},
            {"name": "GitHub", "url": f"https://github.com/{username}", "icon": "💻"},
            {"name": "Reddit", "url": f"https://reddit.com/user/{username}", "icon": "👁"},
            {"name": "Telegram", "url": f"https://t.me/{username}", "icon": "📱"}
        ]
        
        found_sites = []
        for site in social_sites:
            try:
                response = requests.get(site["url"], timeout=5, allow_redirects=True)
                if response.status_code == 200:
                    found_sites.append(site)
            except:
                continue
        
        bot.delete_message(message.chat.id, loading.message_id)
        
        text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>👤 USERNAME SEARCH</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Username:</b> <code>{username}</code>
<b>Found on {len(found_sites)} platforms:</b>
"""
        if found_sites:
            for site in found_sites:
                text += f"{site['icon']} <b>{site['name']}:</b> <a href='{site['url']}'>{site['url']}</a>\n"
        else:
            text += "❌ <b>Not found on any platforms</b>\n"
        
        db.add_api_usage(user_id)
        bot.send_message(message.chat.id, add_footer(text, user_id), disable_web_page_preview=True)
        
    except Exception as e:
        bot.delete_message(message.chat.id, loading.message_id)
        bot.send_message(message.chat.id, add_footer(f"❌ Error: {str(e)}\n<i>1 credit refunded</i>", user_id))
        db.add_credits(user_id, 1)

@bot.message_handler(func=lambda m: m.text == "📧 Email Lookup")
def email_lookup_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("📧 <b>Enter email address:</b>\n<i>Example: example@gmail.com</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "email", "Email Lookup"))

@bot.message_handler(func=lambda m: m.text == "🏦 IFSC Checker")
def ifsc_checker_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🏦 <b>Enter IFSC code:</b>\n<i>Example: SBIN0001234</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "ifsc", "IFSC Checker"))

@bot.message_handler(func=lambda m: m.text == "🆔 PAN Card")
def pan_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🆔 <b>Enter PAN card number:</b>\n<i>Example: ABCDE1234F</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "pan", "PAN Card"))

@bot.message_handler(func=lambda m: m.text == "🎮 FF Info")
def ff_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🎮 <b>Enter Free Fire UID:</b>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "ff_info", "Free Fire Info"))

@bot.message_handler(func=lambda m: m.text == "🎮 FF Ban Check")
def ff_ban_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🎮 <b>Enter Free Fire UID for ban check:</b>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "ff_ban", "FF Ban Check"))

@bot.message_handler(func=lambda m: m.text == "💻 GitHub")
def github_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("💻 <b>Enter GitHub username:</b>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "github", "GitHub Info"))

@bot.message_handler(func=lambda m: m.text == "👨‍👩‍👧‍👦 Num to Family")
def num_to_family_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("👨‍👩‍👧‍👦 <b>Enter phone number:</b>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "number_to_family", "Number to Family"))

@bot.message_handler(func=lambda m: m.text == "👤 Num to Owner")
def num_to_owner_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("👤 <b>Enter phone number:</b>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "number_to_owner", "Number to Owner"))

@bot.message_handler(func=lambda m: m.text == "🏦 FamPay")
def fampay_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🏦 <b>Enter FamPay ID:</b>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "fampay", "FamPay"))

# ===== NEW TOOL HANDLERS =====
@bot.message_handler(func=lambda m: m.text == "🆔 Aadhaar Info")
def aadhaar_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🆔 <b>Enter Aadhaar Number:</b>\n<i>Example: 1234 5678 9012</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "aadhaar", "Aadhaar Info"))

@bot.message_handler(func=lambda m: m.text == "📋 PAN Info")
def new_pan_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("📋 <b>Enter PAN Card Number:</b>\n<i>Example: ABCDE1234F</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "new_pan", "PAN Info"))

@bot.message_handler(func=lambda m: m.text == "🏢 GST Info")
def gst_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🏢 <b>Enter GST Number:</b>\n<i>Example: 27AAAAA0000A1Z5</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "gst", "GST Info"))

@bot.message_handler(func=lambda m: m.text == "🏦 IFSC Lookup")
def new_ifsc_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🏦 <b>Enter IFSC Code:</b>\n<i>Example: SBIN0001234</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "new_ifsc", "IFSC Lookup"))

@bot.message_handler(func=lambda m: m.text == "💳 BIN Lookup")
def new_bin_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("💳 <b>Enter 6-digit BIN:</b>\n<i>Example: 414709</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "new_bin", "BIN Lookup"))

@bot.message_handler(func=lambda m: m.text == "🌐 Domain Info")
def domain_info_handler(message):
    user_id = str(message.from_user.id)
    if not db.deduct_credits(user_id, 1):
        bot.send_message(message.chat.id, add_footer(f"""
❌ <b>INSUFFICIENT CREDITS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Credits:</b> <code>{db.get_user_credits(user_id)}</code>
<b>Required:</b> <code>1 credit</code>
        """, user_id))
        return
    msg = bot.send_message(message.chat.id, add_footer("🌐 <b>Enter Domain Name:</b>\n<i>Example: google.com</i>", user_id))
    bot.register_next_step_handler(msg, lambda m: process_tool(m, "domain", "Domain Info"))

def process_tool(message, tool_type, tool_name):
    """Process tool API request"""
    user_id = str(message.from_user.id)
    loading = animated_loading(message.chat.id, f"🔍 Checking {tool_name}")
    
    try:
        query = message.text.strip()
        
        if tool_type in API_ENDPOINTS:
            api_url = API_ENDPOINTS[tool_type].format(query)
            response = requests.get(api_url, timeout=10)
            
            bot.delete_message(message.chat.id, loading.message_id)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>✅ {tool_name.upper()} RESULT</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Query:</b> <code>{query}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Response:</b>
<code>{json.dumps(data, indent=2, ensure_ascii=False)}</code>
"""
                    db.add_api_usage(user_id)
                except:
                    text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>✅ {tool_name.upper()} RESULT</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Query:</b> <code>{query}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Status:</b> <code>✅ Data retrieved successfully</code>
"""
                    db.add_api_usage(user_id)
            else:
                text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>❌ API ERROR</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Tool:</b> <code>{tool_name}</code>
<b>Status Code:</b> <code>{response.status_code}</code>
<b>Error:</b> Could not retrieve information
<code>━━━━━━━━━━━━━━━━━━━━</code>
<i>1 credit has been refunded</i>
"""
                db.add_credits(user_id, 1)
        else:
            text = f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>❌ TOOL NOT AVAILABLE</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
This tool is currently unavailable.
<code>━━━━━━━━━━━━━━━━━━━━</code>
<i>1 credit has been refunded</i>
"""
            db.add_credits(user_id, 1)
        
        bot.send_message(message.chat.id, add_footer(text, user_id))
        
    except Exception as e:
        bot.delete_message(message.chat.id, loading.message_id)
        bot.send_message(message.chat.id, add_footer(f"""
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>❌ ERROR</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Error:</b> <code>{str(e)}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<i>1 credit has been refunded</i>
""", user_id))
        db.add_credits(user_id, 1)

# ===== DASHBOARD =====
@bot.message_handler(func=lambda m: m.text == "📊 Dashboard")
def dashboard_handler(message):
    user_id = str(message.from_user.id)
    user_data = db.get_user(user_id)
    
    if not user_data:
        bot.send_message(message.chat.id, add_footer("❌ User data not found. Send /start first.", user_id))
        return
    
    credits = user_data['credits']
    referrals = user_data['referrals']
    api_uses = user_data['api_uses']
    total_ads = user_data.get('total_ads', 0)
    
    text = f"""
<b>📊 USER DASHBOARD</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>👤 User:</b> <code>{message.from_user.first_name}</code>
<b>🆔 ID:</b> <code>{user_id}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>💰 CREDITS:</b>
<b>Available:</b> <code>{credits}</code>
<b>API Uses:</b> <code>{api_uses}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📺 ADS EARNED:</b>
<b>Ads Watched:</b> <code>{total_ads}</code>
<b>Credits from Ads:</b> <code>{total_ads * 20}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>👥 REFERRALS:</b>
<b>Total:</b> <code>{referrals}</code>
<b>Credits Earned:</b> <code>{referrals * 10}</code>
"""
    bot.send_message(message.chat.id, add_footer(text, user_id))

# ===== REFERRALS =====
@bot.message_handler(func=lambda m: m.text == "👥 Referrals")
def referrals_handler(message):
    user_id = str(message.from_user.id)
    user_data = db.get_user(user_id)
    
    if not user_data:
        bot.send_message(message.chat.id, add_footer("❌ User data not found. Send /start first.", user_id))
        return
    
    referrals = user_data['referrals']
    earned = referrals * 10
    referral_link = generate_referral_link(user_id)
    
    text = f"""
<b>👥 REFERRAL SYSTEM</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Your Referrals:</b> <code>{referrals}</code>
<b>Credits Earned:</b> <code>{earned}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>🎁 REWARDS:</b>
<code>┌ 1 Referral = 10 Credits</code>
<code>├ 10 Referrals = API Access</code>
<code>└ 50 Referrals = Free Custom Bot</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>🔗 YOUR LINK:</b>
<code>{referral_link}</code>
"""
    bot.send_message(message.chat.id, add_footer(text, user_id), disable_web_page_preview=True)

# ===== HELP =====
@bot.message_handler(func=lambda m: m.text == "ℹ️ Help")
def help_handler(message):
    user_id = str(message.from_user.id)
    
    text = f"""
<b>ℹ️ HELP & GUIDE</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>🛠️ AVAILABLE TOOLS (1 credit each):</b>
<code>┌ 📱 Number Info - Phone number details</code>
<code>├ 🚗 Vehicle Info - Vehicle RC details</code>
<code>├ 💳 BIN Checker - Credit card BIN info</code>
<code>├ 🌐 IP Lookup - IP geolocation</code>
<code>├ 👤 Username Search - Social media search</code>
<code>├ 📧 Email Lookup - Email validation</code>
<code>├ 🏦 IFSC Checker - Bank IFSC details</code>
<code>├ 🆔 PAN Card - PAN card information</code>
<code>├ 🎮 FF Info - Free Fire account info</code>
<code>├ 🎮 FF Ban Check - Free Fire ban status</code>
<code>├ 💻 GitHub - GitHub profile info</code>
<code>├ 👨‍👩‍👧‍👦 Num to Family - Family details</code>
<code>├ 👤 Num to Owner - Owner information</code>
<code>├ 🏦 FamPay - FamPay account lookup</code>
<code>├ 🆔 Aadhaar Info - Aadhaar information</code>
<code>├ 📋 PAN Info - PAN card details</code>
<code>├ 🏢 GST Info - GST number lookup</code>
<code>├ 🏦 IFSC Lookup - IFSC code details</code>
<code>├ 💳 BIN Lookup - Credit card BIN info</code>
<code>└ 🌐 Domain Info - Domain WHOIS information</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>💰 EARN CREDITS:</b>
<code>┌ New users: 20 FREE credits</code>
<code>├ 📺 Watch Ads: 20 credits per 30s video</code>
<code>├ 👥 Referral: 10 credits per join</code>
<code>└ Buy credits: {DEVELOPER_USERNAME}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📞 SUPPORT:</b>
{DEVELOPER_USERNAME}
"""
    bot.send_message(message.chat.id, add_footer(text, user_id))

# ===== ADMIN SYSTEM =====
@bot.message_handler(commands=['admin'])
def admin_command(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        bot.send_message(message.chat.id, add_footer("❌ <b>ACCESS DENIED</b>\nThis command is for administrators only."))
        return
    
    total_users = db.get_total_users()
    total_credits = db.get_total_credits()
    
    text = f"""
<b>👑 ADMIN CONTROL PANEL</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Welcome, Admin!</b>
<b>Admin ID:</b> <code>{user_id}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📊 SYSTEM STATS:</b>
<b>Total Users:</b> <code>{total_users}</code>
<b>Total Credits:</b> <code>{total_credits}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Select an action from menu:</b>
"""
    bot.send_message(message.chat.id, add_footer(text, str(user_id)), reply_markup=get_admin_menu())

@bot.message_handler(func=lambda m: m.text == "📊 Admin Stats")
def admin_stats_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    total_users = db.get_total_users()
    total_credits = db.get_total_credits()
    users = db.get_all_users()
    
    banned_count = sum(1 for u in users if u[9] == 1)
    total_api_uses = sum(u[7] for u in users)
    total_ads = 0
    for user in users:
        user_data = db.get_user(user[0])
        total_ads += user_data.get('total_ads', 0) if user_data else 0
    
    text = f"""
<b>📊 ADMIN STATISTICS</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>👥 USER STATS:</b>
<b>Total Users:</b> <code>{total_users}</code>
<b>Banned Users:</b> <code>{banned_count}</code>
<b>Total Credits:</b> <code>{total_credits}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📺 AD STATS:</b>
<b>Total Ads Watched:</b> <code>{total_ads}</code>
<b>Credits Given via Ads:</b> <code>{total_ads * 20}</code>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>📈 USAGE:</b>
<b>Total API Uses:</b> <code>{total_api_uses}</code>
"""
    bot.send_message(message.chat.id, add_footer(text, str(user_id)))

@bot.message_handler(func=lambda m: m.text == "👤 All Users")
def all_users_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    users = db.get_all_users()
    if not users:
        bot.send_message(message.chat.id, add_footer("No users found.", str(user_id)))
        return
    
    text = f"""
<b>👥 ALL USERS ({len(users)} total)</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>TOP 15 USERS:</b>
"""
    
    for i, user in enumerate(users[:15], 1):
        username = user[1] if user[1] != 'N/A' else 'NoUsername'
        name = user[2][:15] if user[2] != 'N/A' else 'User'
        credits = user[5]
        text += f"<code>{i:2d}. @{username[:15]:15s} - {name:15s} - {credits:5d} credits</code>\n"
    
    if len(users) > 15:
        text += f"\n<code>... and {len(users)-15} more users</code>"
    
    bot.send_message(message.chat.id, add_footer(text, str(user_id)))

@bot.message_handler(func=lambda m: m.text == "💰 Add Credits")
def add_credits_admin_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    msg = bot.send_message(message.chat.id, add_footer("💰 <b>ADD CREDITS</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n<b>Format:</b> UserID:Amount\n<b>Example:</b> 123456789:100", str(user_id)))
    bot.register_next_step_handler(msg, process_add_credits_admin)

def process_add_credits_admin(message):
    user_id = str(message.from_user.id)
    
    try:
        parts = message.text.strip().split(':')
        if len(parts) != 2:
            bot.send_message(message.chat.id, add_footer("❌ <b>INVALID FORMAT</b>\nFormat: UserID:Amount", user_id))
            return
        
        target_id, amount_str = parts
        amount = int(amount_str)
        
        if amount <= 0 or amount > 10000:
            bot.send_message(message.chat.id, add_footer("❌ <b>INVALID AMOUNT</b>\nAmount must be 1-10000", user_id))
            return
        
        target_user = db.get_user(target_id)
        if not target_user:
            bot.send_message(message.chat.id, add_footer("❌ User not found!", user_id))
            return
        
        db.add_credits(target_id, amount)
        new_balance = db.get_user_credits(target_id)
        
        text = f"""
✅ <b>CREDITS ADDED</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>User ID:</b> <code>{target_id}</code>
<b>Amount Added:</b> <code>{amount} credits</code>
<b>New Balance:</b> <code>{new_balance} credits</code>
"""
        bot.send_message(message.chat.id, add_footer(text, user_id))
        
    except Exception as e:
        bot.send_message(message.chat.id, add_footer(f"❌ Error: {str(e)}", user_id))

@bot.message_handler(func=lambda m: m.text == "🎁 Bulk Credits")
def bulk_credits_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    msg = bot.send_message(message.chat.id, add_footer("🎁 <b>BULK CREDITS</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n<b>Enter amount to give ALL users:</b>\n<i>Max: 1000 credits per user</i>", str(user_id)))
    bot.register_next_step_handler(msg, process_bulk_credits)

def process_bulk_credits(message):
    user_id = str(message.from_user.id)
    
    try:
        amount = int(message.text.strip())
        if amount <= 0 or amount > 1000:
            bot.send_message(message.chat.id, add_footer("❌ <b>INVALID AMOUNT</b>\nAmount must be 1-1000", user_id))
            return
        
        loading = bot.send_message(message.chat.id, "🎁 Adding credits to all users...")
        
        users = db.get_all_users()
        for user in users:
            db.add_credits(user[0], amount)
        
        bot.delete_message(message.chat.id, loading.message_id)
        
        text = f"""
✅ <b>BULK CREDITS DISTRIBUTED</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Amount per User:</b> <code>{amount} credits</code>
<b>Total Users:</b> <code>{len(users)}</code>
<b>Total Distributed:</b> <code>{amount * len(users)} credits</code>
"""
        bot.send_message(message.chat.id, add_footer(text, user_id))
        
    except Exception as e:
        bot.send_message(message.chat.id, add_footer(f"❌ Error: {str(e)}", user_id))

@bot.message_handler(func=lambda m: m.text == "⛔ Ban User")
def ban_user_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    msg = bot.send_message(message.chat.id, add_footer("⛔ <b>BAN USER</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n<b>Enter User ID to ban:</b>", str(user_id)))
    bot.register_next_step_handler(msg, process_ban_user)

def process_ban_user(message):
    user_id = str(message.from_user.id)
    target_id = message.text.strip()
    
    target_user = db.get_user(target_id)
    if not target_user:
        bot.send_message(message.chat.id, add_footer("❌ User not found!", user_id))
        return
    
    if target_user['banned'] == 1:
        bot.send_message(message.chat.id, add_footer("❌ User is already banned!", user_id))
        return
    
    db.ban_user(target_id)
    text = f"""
⛔ <b>USER BANNED</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>User ID:</b> <code>{target_id}</code>
<b>Username:</b> <code>{target_user['username']}</code>
<b>Name:</b> <code>{target_user['name']}</code>
"""
    bot.send_message(message.chat.id, add_footer(text, user_id))

@bot.message_handler(func=lambda m: m.text == "✅ Unban User")
def unban_user_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    msg = bot.send_message(message.chat.id, add_footer("✅ <b>UNBAN USER</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n<b>Enter User ID to unban:</b>", str(user_id)))
    bot.register_next_step_handler(msg, process_unban_user)

def process_unban_user(message):
    user_id = str(message.from_user.id)
    target_id = message.text.strip()
    
    target_user = db.get_user(target_id)
    if not target_user:
        bot.send_message(message.chat.id, add_footer("❌ User not found!", user_id))
        return
    
    if target_user['banned'] == 0:
        bot.send_message(message.chat.id, add_footer("❌ User is not banned!", user_id))
        return
    
    db.unban_user(target_id)
    text = f"""
✅ <b>USER UNBANNED</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>User ID:</b> <code>{target_id}</code>
<b>Username:</b> <code>{target_user['username']}</code>
<b>Name:</b> <code>{target_user['name']}</code>
"""
    bot.send_message(message.chat.id, add_footer(text, user_id))

@bot.message_handler(func=lambda m: m.text == "📢 Broadcast")
def broadcast_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    msg = bot.send_message(message.chat.id, add_footer("📢 <b>BROADCAST MESSAGE</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\n<b>Enter your broadcast message:</b>", str(user_id)))
    bot.register_next_step_handler(msg, process_broadcast)

def process_broadcast(message):
    user_id = str(message.from_user.id)
    broadcast_msg = message.text
    
    users = db.get_all_users()
    total_users = len(users)
    
    loading = bot.send_message(message.chat.id, "📢 Sending broadcast to all users...")
    
    success = 0
    failed = 0
    
    for user in users:
        try:
            if user[9] == 0:
                bot.send_message(int(user[0]), add_footer(f"""
📢 <b>BROADCAST MESSAGE</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
{broadcast_msg}
""", user[0]))
                success += 1
                time.sleep(0.1)
        except:
            failed += 1
    
    bot.delete_message(message.chat.id, loading.message_id)
    
    text = f"""
✅ <b>BROADCAST COMPLETED</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Total Users:</b> <code>{total_users}</code>
<b>Successful:</b> <code>{success}</code>
<b>Failed:</b> <code>{failed}</code>
"""
    bot.send_message(message.chat.id, add_footer(text, user_id))

@bot.message_handler(func=lambda m: m.text == "📥 Export Data")
def export_data_handler(message):
    user_id = message.from_user.id
    if not db.is_admin(user_id):
        return
    
    loading = bot.send_message(message.chat.id, "📥 Exporting user data...")
    
    users = db.get_all_users()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['User ID', 'Username', 'Name', 'Joined', 'Last Seen', 'Credits', 'Referrals', 'API Uses', 'Referred By', 'Banned', 'Total Ads'])
    
    for user in users:
        user_data = db.get_user(user[0])
        total_ads = user_data.get('total_ads', 0) if user_data else 0
        writer.writerow([
            user[0], user[1], user[2],
            datetime.fromtimestamp(user[3]).strftime('%Y-%m-%d %H:%M:%S'),
            datetime.fromtimestamp(user[4]).strftime('%Y-%m-%d %H:%M:%S'),
            user[5], user[6], user[7], user[8],
            'Yes' if user[9] == 1 else 'No',
            total_ads
        ])
    
    output.seek(0)
    csv_data = output.getvalue()
    output.close()
    
    bot.delete_message(message.chat.id, loading.message_id)
    
    filename = f"users_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    bot.send_document(message.chat.id, 
                     (filename, io.BytesIO(csv_data.encode())),
                     caption=add_footer(f"""
📊 <b>DATA EXPORTED</b>
<code>━━━━━━━━━━━━━━━━━━━━</code>
<b>Total Users:</b> <code>{len(users)}</code>
<b>File:</b> <code>{filename}</code>
""", str(user_id)))

@bot.message_handler(func=lambda m: m.text == "🔙 Main Menu")
def back_to_main_handler(message):
    user_id = str(message.from_user.id)
    bot.send_message(message.chat.id, add_footer("🏠 <b>MAIN MENU</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\nWelcome back!\nSelect a tool from menu:", user_id), reply_markup=get_main_menu())

# ===== DEFAULT HANDLER =====
@bot.message_handler(func=lambda m: True)
def default_handler(message):
    user_id = str(message.from_user.id)
    user_data = db.get_user(user_id)
    
    if not user_data:
        bot.send_message(message.chat.id, add_footer("🤔 <b>WELCOME!</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\nSend /start to begin using the bot!"))
        return
    
    if user_data['banned'] == 1:
        return
    
    db.update_last_seen(user_id)
    bot.send_message(message.chat.id, add_footer("💡 <b>USE THE MENU</b>\n<code>━━━━━━━━━━━━━━━━━━━━</code>\nPlease use the menu buttons to access tools.\nIf menu is not visible, send /start", user_id), reply_markup=get_main_menu())

# ===== AUTO-BACKUP THREAD =====
def auto_backup_task():
    while True:
        try:
            time.sleep(6 * 3600)
            db.sync_db_to_txt()
            print(f"✅ Auto-backup completed at {datetime.now()}")
        except Exception as e:
            print(f"❌ Auto-backup error: {e}")
            time.sleep(3600)

backup_thread = threading.Thread(target=auto_backup_task, daemon=True)
backup_thread.start()

# ===== START BOT =====
if __name__ == "__main__":
    print(f"""
╔══════════════════════════════════════╗
║      EXODUS OSINT BOT STARTED       ║
║          Darknyte Exodus            ║
║       {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}       ║
╚══════════════════════════════════════╝

✅ NEW FEATURES ADDED:
├ ✅ New Number Info API (num-free.vercel.app)
├ ✅ Watch 30s Ad & Earn 20 Credits
├ ✅ Adsterra Rewarded Video Integration
├ ✅ Total Ads Watched Tracking
├ ✅ Credits from Ads Stats
├ ✅ Updated Dashboard with Ad Stats

🚀 BOT IS RUNNING...
""")
    
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=30)
    except Exception as e:
        print(f"❌ Bot error: {e}")
        print("🔄 Restarting in 10 seconds...")
        time.sleep(10)
