from __future__ import annotations

import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterator

from flask import Flask, abort, redirect, render_template_string, request, session, url_for

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "tensify_grammar.db"

app = Flask(__name__)
# Untuk deployment, atur SECRET_KEY lewat environment variable.
# Di produksi, aplikasi menolak berjalan tanpa SECRET_KEY.
# Di komputer lokal, kunci acak dibuat otomatis (hanya untuk pengembangan).
_secret = os.environ.get("SECRET_KEY")
if not _secret and os.environ.get("TENSIFY_ENV") == "production":
    raise RuntimeError("SECRET_KEY must be set in production")
app.config["SECRET_KEY"] = _secret or os.urandom(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=365)


# ---------------------------------------------------------------------
# 1. GRAMMAR CONTENT [ PENJELASAN ]
# ---------------------------------------------------------------------

GRAMMAR_TOPICS: list[dict[str, Any]] = [
    {
        "number": 1,
        "slug": "parts-of-speech",
        "title": "Parts of Speech",
        "level": "Basic",
        "description": "Mengenal jenis-jenis kata dan fungsi setiap kata dalam kalimat.",
        "intro": (
            "Parts of Speech adalah pengelompokan kata berdasarkan fungsi atau "
            "perannya dalam sebuah kalimat. Memahami bagian ini akan membantu "
            "kamu menyusun kalimat bahasa Inggris dengan lebih tepat."
        ),
        "sections": [
            {
                "heading": "1. Noun (Kata Benda)",
                "body": "Noun digunakan untuk menyebut orang, tempat, benda, atau gagasan.",
                "examples": ["student = siswa", "school = sekolah", "happiness = kebahagiaan"],
            },
            {
                "heading": "2. Pronoun (Kata Ganti)",
                "body": "Pronoun menggantikan noun agar kalimat tidak mengulang kata benda yang sama.",
                "examples": ["I = saya", "she = dia (perempuan)", "they = mereka"],
            },
            {
                "heading": "3. Verb (Kata Kerja)",
                "body": "Verb menyatakan tindakan atau keadaan.",
                "examples": ["study = belajar", "write = menulis", "seem = tampak"],
            },
            {
                "heading": "4. Adjective (Kata Sifat)",
                "body": "Adjective menjelaskan noun atau pronoun.",
                "examples": ["beautiful = indah", "diligent = rajin", "interesting = menarik"],
            },
            {
                "heading": "5. Adverb (Kata Keterangan)",
                "body": "Adverb menjelaskan verb, adjective, adverb lain, atau keseluruhan kalimat.",
                "examples": ["quickly = dengan cepat", "very = sangat", "carefully = dengan hati-hati"],
            },
            {
                "heading": "6. Preposition (Kata Depan)",
                "body": "Preposition menunjukkan hubungan tempat, waktu, arah, atau hubungan lainnya.",
                "examples": ["in the room = di dalam ruangan", "at 7 o'clock = pukul 7", "to school = ke sekolah"],
            },
            {
                "heading": "7. Conjunction (Kata Hubung)",
                "body": "Conjunction menghubungkan kata, frasa, atau klausa.",
                "examples": ["and = dan", "but = tetapi", "because = karena"],
            },
            {
                "heading": "8. Interjection (Kata Seru)",
                "body": "Interjection mengungkapkan reaksi atau perasaan secara spontan.",
                "examples": ["Wow!", "Oh!", "Ouch!"],
            },
        ],
        "formula": "Subject + Verb + (Object / Complement / Adverb)",
        "examples": [
            ("The diligent student studies English.", "Siswa yang rajin itu belajar bahasa Inggris."),
            ("She speaks clearly.", "Dia berbicara dengan jelas."),
            ("They are happy.", "Mereka bahagia."),
        ],
        "common_mistakes": [
            ("She is a beautifully girl.", "She is a beautiful girl.", "Beautiful adalah adjective yang menjelaskan noun girl."),
            ("He runs quick.", "He runs quickly.", "Quickly adalah adverb yang menjelaskan cara berlari."),
        ],
        "study_tip": "Saat membaca kalimat, coba tandai noun, pronoun, verb, adjective, dan adverb terlebih dahulu.",
    },
    {
        "number": 2,
        "slug": "basic-sentence-structure",
        "title": "Basic Sentence Structure",
        "level": "Basic",
        "description": "Memahami subject, verb, object, complement, dan susunan kalimat.",
        "intro": (
            "Sentence structure adalah susunan unsur-unsur yang membentuk kalimat. "
            "Kalimat bahasa Inggris umumnya membutuhkan subject dan verb agar memiliki "
            "gagasan yang utuh."
        ),
        "sections": [
            {
                "heading": "Subject (S)",
                "body": "Subject adalah orang atau hal yang dibicarakan atau melakukan tindakan.",
                "examples": ["She studies.", "My brother is tall."],
            },
            {
                "heading": "Verb (V)",
                "body": "Verb menunjukkan tindakan atau keadaan subject.",
                "examples": ["They play football.", "He is tired."],
            },
            {
                "heading": "Object (O)",
                "body": "Object menerima tindakan dari verb.",
                "examples": ["She reads a book.", "I love music."],
            },
            {
                "heading": "Complement (C)",
                "body": "Complement melengkapi informasi tentang subject atau object.",
                "examples": ["He is a teacher.", "The soup tastes delicious."],
            },
            {
                "heading": "Adverbial (A)",
                "body": "Adverbial memberi keterangan waktu, tempat, cara, atau alasan.",
                "examples": ["We study at school.", "She arrived yesterday."],
            },
        ],
        "formula": "S + V | S + V + O | S + V + C | S + V + O + A",
        "examples": [
            ("Birds fly.", "Burung-burung terbang. (S + V)"),
            ("Mira reads a novel.", "Mira membaca sebuah novel. (S + V + O)"),
            ("My father is a doctor.", "Ayah saya seorang dokter. (S + V + C)"),
            ("They play badminton after school.", "Mereka bermain bulu tangkis sepulang sekolah. (S + V + O + A)"),
        ],
        "common_mistakes": [
            ("Every morning goes to school.", "She goes to school every morning.", "Kalimat membutuhkan subject yang jelas."),
            ("She a student.", "She is a student.", "Kalimat nominal membutuhkan to be."),
        ],
        "study_tip": "Cari subject dan verb terlebih dahulu. Setelah itu, identifikasi object, complement, atau keterangan jika ada.",
    },
    {
        "number": 3,
        "slug": "verbal-and-nominal-sentences",
        "title": "Verbal and Nominal Sentences",
        "level": "Basic",
        "description": "Membedakan kalimat yang menggunakan action verb dan to be.",
        "intro": (
            "Dalam pembelajaran dasar, kalimat verbal menggunakan kata kerja utama "
            "untuk menyatakan tindakan. Kalimat nominal menggunakan to be sebagai "
            "penghubung subject dengan noun, adjective, atau keterangan."
        ),
        "sections": [
            {
                "heading": "Verbal Sentence",
                "body": "Menggunakan main verb seperti study, eat, work, atau play.",
                "examples": ["I study English.", "They play chess.", "She writes a letter."],
            },
            {
                "heading": "Nominal Sentence",
                "body": "Menggunakan to be yang sesuai dengan subject dan tense.",
                "examples": ["I am happy.", "He is a student.", "They were at home."],
            },
            {
                "heading": "Choosing the right form",
                "body": "Jangan menambahkan to be sebelum verb utama dalam kalimat simple present biasa. Namun, to be tetap digunakan pada continuous tense dan bentuk tertentu lainnya.",
                "examples": ["Correct: She studies.", "Correct: She is studying.", "Incorrect: She is study."],
            },
        ],
        "formula": "Verbal: S + V | Nominal: S + be + Noun / Adjective / Adverb",
        "examples": [
            ("My sister cooks every day.", "Kakak perempuan saya memasak setiap hari."),
            ("My sister is patient.", "Kakak perempuan saya sabar."),
            ("We were at the library.", "Kami berada di perpustakaan."),
        ],
        "common_mistakes": [
            ("He is play football.", "He plays football.", "Simple Present verbal tidak memakai is sebelum verb utama."),
            ("They happy.", "They are happy.", "Adjective membutuhkan to be dalam kalimat nominal."),
        ],
        "study_tip": "Tanyakan pada diri sendiri: apakah kalimat menyatakan tindakan, atau menjelaskan identitas, sifat, dan keadaan?",
    },
    {
        "number": 4,
        "slug": "auxiliary-verbs",
        "title": "Auxiliary Verbs",
        "level": "Basic–Intermediate",
        "description": "Mengenal kata kerja bantu untuk membentuk pertanyaan, negasi, dan tense.",
        "intro": (
            "Auxiliary verbs adalah kata kerja bantu yang membantu main verb membentuk "
            "struktur kalimat, termasuk pertanyaan, kalimat negatif, perfect tense, "
            "dan continuous tense."
        ),
        "sections": [
            {
                "heading": "Be",
                "body": "Am, is, are, was, dan were digunakan dalam kalimat nominal serta continuous forms.",
                "examples": ["She is reading.", "They were studying."],
            },
            {
                "heading": "Do",
                "body": "Do, does, dan did membantu membentuk pertanyaan serta kalimat negatif pada beberapa bentuk simple tense.",
                "examples": ["Do you understand?", "He does not work here.", "Did they arrive?"],
            },
            {
                "heading": "Have",
                "body": "Have, has, dan had digunakan untuk membentuk perfect tenses.",
                "examples": ["I have finished.", "She has left.", "We had eaten."],
            },
            {
                "heading": "Modal auxiliaries",
                "body": "Can, could, will, would, should, may, might, dan must menyatakan kemampuan, kemungkinan, kewajiban, atau makna lainnya.",
                "examples": ["I can swim.", "You should rest.", "It might rain."],
            },
        ],
        "formula": "S + auxiliary + main verb / complement",
        "examples": [
            ("Does she like tea?", "Apakah dia menyukai teh?"),
            ("They are watching a movie.", "Mereka sedang menonton film."),
            ("We have completed the task.", "Kami telah menyelesaikan tugas."),
        ],
        "common_mistakes": [
            ("Does she likes coffee?", "Does she like coffee?", "Setelah does, gunakan base form (V1)."),
            ("He don't know.", "He doesn't know.", "Gunakan doesn't untuk subject he, she, atau it."),
        ],
        "study_tip": "Hafalkan fungsi do/be/have terlebih dahulu, lalu pelajari bentuk yang sesuai dengan subject dan tense.",
    },
    {
        "number": 5,
        "slug": "subject-verb-agreement",
        "title": "Subject–Verb Agreement",
        "level": "Intermediate",
        "description": "Menyesuaikan bentuk verb dengan subject dalam kalimat.",
        "intro": (
            "Subject–Verb Agreement adalah aturan kesesuaian antara subject dan verb. "
            "Dalam Simple Present, subject orang ketiga tunggal biasanya menggunakan "
            "verb dengan akhiran -s atau -es."
        ),
        "sections": [
            {
                "heading": "Singular subject",
                "body": "He, she, it, atau satu nama orang/benda umumnya memakai verb + s/es dalam Simple Present.",
                "examples": ["She works.", "Rina watches TV.", "The cat sleeps."],
            },
            {
                "heading": "Plural subject",
                "body": "We, they, you, dan subject jamak menggunakan base form pada Simple Present.",
                "examples": ["They work.", "The students study.", "We watch TV."],
            },
            {
                "heading": "Be verbs",
                "body": "Am digunakan dengan I; is dengan he/she/it; are dengan you/we/they.",
                "examples": ["I am ready.", "He is ready.", "They are ready."],
            },
            {
                "heading": "Special subjects",
                "body": "Kata seperti everyone, somebody, each, dan every biasanya dianggap singular.",
                "examples": ["Everyone is here.", "Each student has a book."],
            },
        ],
        "formula": "He / She / It + V-s/es | I / You / We / They + V1",
        "examples": [
            ("The teacher explains the lesson.", "Guru itu menjelaskan pelajaran."),
            ("My friends live nearby.", "Teman-teman saya tinggal di dekat sini."),
            ("Everyone wants to learn.", "Semua orang ingin belajar."),
        ],
        "common_mistakes": [
            ("She go to school.", "She goes to school.", "She adalah third-person singular."),
            ("Everyone are happy.", "Everyone is happy.", "Everyone dianggap singular."),
        ],
        "study_tip": "Jangan hanya melihat kata yang paling dekat dengan verb. Temukan subject utama dalam kalimat.",
    },
    {
        "number": 6,
        "slug": "articles",
        "title": "Articles: A, An, and The",
        "level": "Basic–Intermediate",
        "description": "Memahami penggunaan artikel sebelum noun.",
        "intro": (
            "Articles adalah kata yang diletakkan sebelum noun. A dan an biasanya "
            "digunakan untuk menyebut satu benda yang belum spesifik, sedangkan the "
            "digunakan ketika benda atau orang yang dimaksud sudah jelas atau spesifik."
        ),
        "sections": [
            {
                "heading": "A",
                "body": "Digunakan sebelum singular countable noun yang diawali bunyi konsonan.",
                "examples": ["a book", "a university", "a teacher"],
            },
            {
                "heading": "An",
                "body": "Digunakan sebelum singular countable noun yang diawali bunyi vokal.",
                "examples": ["an apple", "an hour", "an umbrella"],
            },
            {
                "heading": "The",
                "body": "Digunakan ketika pendengar atau pembaca mengetahui benda yang dimaksud, atau benda tersebut spesifik.",
                "examples": ["the sun", "the book on the table", "the teacher we met"],
            },
            {
                "heading": "Zero article",
                "body": "Dalam konteks umum, plural nouns dan uncountable nouns sering tidak memakai article.",
                "examples": ["I like music.", "Books are useful.", "Water is important."],
            },
        ],
        "formula": "A / An / The + Noun",
        "examples": [
            ("I saw a bird. The bird was blue.", "Saya melihat seekor burung. Burung itu berwarna biru."),
            ("She is an engineer.", "Dia seorang insinyur."),
            ("We need water.", "Kami membutuhkan air."),
        ],
        "common_mistakes": [
            ("She is a honest person.", "She is an honest person.", "Honest diawali bunyi vokal karena h tidak dilafalkan."),
            ("I have an university book.", "I have a university book.", "University diawali bunyi /juː/ yang merupakan bunyi konsonan."),
        ],
        "study_tip": "Perhatikan bunyi awal kata, bukan hanya huruf pertamanya, saat memilih a atau an.",
    },
    {
        "number": 7,
        "slug": "prepositions",
        "title": "Prepositions",
        "level": "Basic–Intermediate",
        "description": "Menggunakan kata depan untuk menunjukkan waktu, tempat, dan arah.",
        "intro": (
            "Prepositions menunjukkan hubungan antara noun atau pronoun dengan unsur "
            "lain dalam kalimat. Tiga kelompok yang sering digunakan adalah prepositions "
            "of time, place, dan movement."
        ),
        "sections": [
            {
                "heading": "Prepositions of Time",
                "body": "At digunakan untuk waktu spesifik, on untuk hari/tanggal, dan in untuk bulan/tahun atau periode yang lebih panjang.",
                "examples": ["at 7 p.m.", "on Monday", "in August", "in 2026"],
            },
            {
                "heading": "Prepositions of Place",
                "body": "In menunjukkan di dalam area/ruang, on menunjukkan permukaan, dan at menunjukkan titik atau lokasi tertentu.",
                "examples": ["in the room", "on the table", "at the station"],
            },
            {
                "heading": "Prepositions of Movement",
                "body": "Menunjukkan arah atau perpindahan.",
                "examples": ["to school", "into the room", "across the street"],
            },
        ],
        "formula": "Preposition + Noun / Pronoun / Noun Phrase",
        "examples": [
            ("The class starts at eight.", "Kelas dimulai pukul delapan."),
            ("My birthday is in June.", "Ulang tahun saya pada bulan Juni."),
            ("The keys are on the desk.", "Kunci-kunci itu berada di atas meja."),
        ],
        "common_mistakes": [
            ("I was born at 2010.", "I was born in 2010.", "Gunakan in untuk tahun."),
            ("The meeting is in Monday.", "The meeting is on Monday.", "Gunakan on untuk hari."),
        ],
        "study_tip": "Ingat pola dasar at = waktu spesifik, on = hari/tanggal, in = periode lebih panjang. Pelajari pengecualiannya setelah memahami pola dasar.",
    },
    {
        "number": 8,
        "slug": "modal-verbs",
        "title": "Modal Verbs",
        "level": "Intermediate",
        "description": "Menyatakan kemampuan, izin, kemungkinan, saran, dan kewajiban.",
        "intro": (
            "Modal verbs adalah auxiliary verbs yang memberi makna tambahan pada "
            "main verb, seperti kemampuan, kemungkinan, izin, saran, atau kewajiban. "
            "Setelah modal, gunakan base form (V1)."
        ),
        "sections": [
            {
                "heading": "Ability",
                "body": "Can dan could dapat digunakan untuk menyatakan kemampuan.",
                "examples": ["I can swim.", "She could read when she was five."],
            },
            {
                "heading": "Permission and requests",
                "body": "Can, could, dan may dapat digunakan untuk meminta izin atau menyampaikan permintaan.",
                "examples": ["May I come in?", "Could you help me?"],
            },
            {
                "heading": "Advice and obligation",
                "body": "Should sering digunakan untuk saran; must dan have to untuk kewajiban sesuai konteks.",
                "examples": ["You should study.", "We must follow the rules."],
            },
            {
                "heading": "Possibility",
                "body": "May, might, dan could dapat menyatakan kemungkinan.",
                "examples": ["It may rain.", "They might be late."],
            },
        ],
        "formula": "Subject + Modal + Base Verb (V1)",
        "examples": [
            ("You should drink enough water.", "Kamu sebaiknya minum air yang cukup."),
            ("He can speak English.", "Dia bisa berbicara bahasa Inggris."),
            ("Students must wear their uniforms.", "Siswa harus mengenakan seragam mereka."),
        ],
        "common_mistakes": [
            ("She can speaks English.", "She can speak English.", "Setelah modal, gunakan V1 tanpa -s."),
            ("He must to study.", "He must study.", "Modal langsung diikuti base verb, tanpa to."),
        ],
        "study_tip": "Ingat aturan paling penting: modal + V1. Pelajari perbedaan makna setiap modal melalui contoh konteks.",
    },
    {
        "number": 9,
        "slug": "question-forms-and-tags",
        "title": "Question Forms and Question Tags",
        "level": "Intermediate",
        "description": "Membentuk pertanyaan dan menambahkan question tags.",
        "intro": (
            "Question forms digunakan untuk meminta informasi atau jawaban. "
            "Question tags adalah pertanyaan pendek di akhir pernyataan untuk "
            "memastikan informasi atau meminta persetujuan."
        ),
        "sections": [
            {
                "heading": "Yes / No Questions",
                "body": "Pertanyaan yang biasanya dijawab dengan yes atau no. Auxiliary atau be diletakkan sebelum subject.",
                "examples": ["Do you study English?", "Is she your friend?", "Did they call you?"],
            },
            {
                "heading": "Wh- Questions",
                "body": "Menggunakan what, where, when, why, who, which, atau how untuk meminta informasi tertentu.",
                "examples": ["Where do you live?", "Why are you late?", "What did she buy?"],
            },
            {
                "heading": "Question Tags",
                "body": "Pernyataan positif biasanya diikuti tag negatif, sedangkan pernyataan negatif biasanya diikuti tag positif.",
                "examples": ["You are ready, aren't you?", "She doesn't drive, does she?"],
            },
        ],
        "formula": "Auxiliary / Be + Subject + ...? | Positive statement, negative tag",
        "examples": [
            ("Do they play badminton?", "Apakah mereka bermain bulu tangkis?"),
            ("Where does he work?", "Di mana dia bekerja?"),
            ("You like music, don't you?", "Kamu suka musik, bukan?"),
        ],
        "common_mistakes": [
            ("Where you live?", "Where do you live?", "Simple Present membutuhkan do/does untuk pertanyaan verbal."),
            ("She is kind, is she?", "She is kind, isn't she?", "Pernyataan positif biasanya memakai tag negatif."),
        ],
        "study_tip": "Tentukan tense dan auxiliary kalimat terlebih dahulu sebelum menyusun pertanyaan atau question tag.",
    },
    {
        "number": 10,
        "slug": "active-and-passive-voice",
        "title": "Active and Passive Voice",
        "level": "Intermediate–Advanced",
        "description": "Memahami kalimat aktif dan pasif serta perubahan fokus kalimat.",
        "intro": (
            "Active voice menekankan pihak yang melakukan tindakan. Passive voice "
            "menekankan penerima tindakan. Passive voice dibentuk dengan be + past "
            "participle (V3), sesuai tense yang digunakan."
        ),
        "sections": [
            {
                "heading": "Active Voice",
                "body": "Subject melakukan tindakan terhadap object.",
                "examples": ["The students clean the classroom.", "Mira wrote the letter."],
            },
            {
                "heading": "Passive Voice",
                "body": "Object pada kalimat aktif menjadi subject pada kalimat pasif. Gunakan be + V3.",
                "examples": ["The classroom is cleaned by the students.", "The letter was written by Mira."],
            },
            {
                "heading": "When to use passive voice",
                "body": "Passive voice digunakan ketika pelaku tidak diketahui, tidak penting, atau fokus pembicaraan ada pada penerima tindakan.",
                "examples": ["My phone was stolen.", "English is spoken in many countries."],
            },
        ],
        "formula": "Active: S + V + O | Passive: O + be + V3 (+ by + agent)",
        "examples": [
            ("The chef cooks the meal.", "The meal is cooked by the chef. — Makanan itu dimasak oleh koki."),
            ("They built this bridge.", "This bridge was built by them. — Jembatan ini dibangun oleh mereka."),
            ("Someone has opened the door.", "The door has been opened. — Pintu itu telah dibuka."),
        ],
        "common_mistakes": [
            ("The room cleaned every day.", "The room is cleaned every day.", "Passive Simple Present membutuhkan is/am/are + V3."),
            ("The cake was ate.", "The cake was eaten.", "Passive voice menggunakan past participle (V3), bukan V2."),
        ],
        "study_tip": "Identifikasi object dan tense pada kalimat aktif. Setelah itu, pilih bentuk be yang sesuai dan gunakan V3.",
    },
    {
        "number": 11,
        "slug": "elliptical-sentences",
        "title": "Elliptical Sentences",
        "level": "Advanced",
        "description": "Menghindari pengulangan kata dengan menghilangkan unsur yang sudah dipahami.",
        "intro": (
            "Elliptical sentences adalah bentuk kalimat yang menghilangkan bagian "
            "tertentu karena informasinya sudah jelas dari konteks. Tujuannya membuat "
            "kalimat lebih ringkas tanpa mengubah maksud."
        ),
        "sections": [
            {
                "heading": "So / Too",
                "body": "Digunakan untuk menyatakan bahwa seseorang memiliki keadaan atau melakukan hal yang sama dalam kalimat positif.",
                "examples": ["I like tea, and she does too.", "I am tired, and so is he."],
            },
            {
                "heading": "Either / Neither",
                "body": "Either digunakan dalam persetujuan negatif di akhir kalimat; neither dapat digunakan dengan pola inversi.",
                "examples": ["I don't like coffee, and she doesn't either.", "I can't swim, and neither can he."],
            },
            {
                "heading": "Do / Does / Did as substitutes",
                "body": "Do, does, atau did dapat menggantikan verb phrase agar tidak terjadi pengulangan.",
                "examples": ["She studies harder than I do.", "He plays football, and I do too."],
            },
        ],
        "formula": "Subject + auxiliary + too / either | So / Neither + auxiliary + subject",
        "examples": [
            ("Rina is happy, and so am I.", "Rina bahagia, dan saya juga."),
            ("They don't eat meat, and we don't either.", "Mereka tidak makan daging, dan kami juga tidak."),
            ("He can sing, and so can his sister.", "Dia bisa bernyanyi, begitu juga saudara perempuannya."),
        ],
        "common_mistakes": [
            ("I am hungry, and so do she.", "I am hungry, and so is she.", "Gunakan auxiliary yang sama dengan kalimat asal."),
            ("She doesn't like tea, and I don't too.", "She doesn't like tea, and I don't either.", "Either digunakan untuk persetujuan negatif pada akhir kalimat."),
        ],
        "study_tip": "Perhatikan auxiliary pada kalimat pertama. Auxiliary itulah petunjuk utama untuk membentuk elliptical sentence.",
    },
]


# ---------------------------------------------------------------------
# 2. PRACTICE QUESTION BANK
# Each question points to a topic that students can review.
# ---------------------------------------------------------------------

QUESTIONS: list[dict[str, Any]] = [
    {
        "id": 1, "topic": "parts-of-speech",
        "question": "In the sentence 'She sings beautifully', what part of speech is 'beautifully'?",
        "choices": ["Noun", "Adjective", "Adverb", "Verb"],
        "answer": 2,
        "explanation": "'Beautifully' menjelaskan bagaimana cara she sings. Kata yang menjelaskan verb adalah adverb.",
        "wrong_explanation": "Beautifully bukan nama benda, bukan kata sifat yang menjelaskan noun, dan bukan tindakan utama. Kata ini menjelaskan cara suatu tindakan dilakukan.",
    },
    {
        "id": 2, "topic": "parts-of-speech",
        "question": "Which word is a pronoun?",
        "choices": ["Quickly", "They", "Beautiful", "School"],
        "answer": 1,
        "explanation": "'They' adalah pronoun karena menggantikan nama orang atau benda dalam bentuk jamak.",
        "wrong_explanation": "Quickly adalah adverb, beautiful adalah adjective, dan school adalah noun.",
    },
    {
        "id": 3, "topic": "basic-sentence-structure",
        "question": "Identify the object: 'Maya reads a novel.'",
        "choices": ["Maya", "Reads", "A novel", "There is no object"],
        "answer": 2,
        "explanation": "'A novel' menerima tindakan dari verb 'reads', sehingga berfungsi sebagai object.",
        "wrong_explanation": "Maya adalah subject, reads adalah verb, sedangkan a novel adalah sesuatu yang dibaca.",
    },
    {
        "id": 4, "topic": "basic-sentence-structure",
        "question": "Which sentence has the pattern S + V + C?",
        "choices": ["Birds fly.", "She is a doctor.", "I read a book.", "They play outside."],
        "answer": 1,
        "explanation": "'She' adalah subject, 'is' adalah linking verb, dan 'a doctor' adalah complement yang menjelaskan subject.",
        "wrong_explanation": "Pola S + V + C membutuhkan complement yang melengkapi atau menjelaskan subject.",
    },
    {
        "id": 5, "topic": "verbal-and-nominal-sentences",
        "question": "Which one is a verbal sentence?",
        "choices": ["He is clever.", "They are students.", "She writes poems.", "I am at home."],
        "answer": 2,
        "explanation": "'Writes' adalah main verb yang menyatakan tindakan, jadi kalimat tersebut verbal.",
        "wrong_explanation": "Pilihan lainnya memakai to be untuk menghubungkan subject dengan adjective, noun, atau keterangan.",
    },
    {
        "id": 6, "topic": "verbal-and-nominal-sentences",
        "question": "Choose the correct sentence.",
        "choices": ["She is beautiful.", "She beautiful.", "She are beautiful.", "She be beautiful."],
        "answer": 0,
        "explanation": "Beautiful adalah adjective. Kalimat nominal membutuhkan to be; untuk she, gunakan is.",
        "wrong_explanation": "She membutuhkan is, bukan are atau be. Adjective tidak dapat langsung diletakkan setelah subject tanpa linking verb dalam pola ini.",
    },
    {
        "id": 7, "topic": "auxiliary-verbs",
        "question": "___ your brother work here?",
        "choices": ["Do", "Does", "Is", "Has"],
        "answer": 1,
        "explanation": "Brother adalah subject tunggal orang ketiga. Pertanyaan Simple Present verbal menggunakan does.",
        "wrong_explanation": "Do digunakan dengan I/you/we/they. Is untuk kalimat dengan be, sedangkan has bukan auxiliary yang tepat untuk pola ini.",
    },
    {
        "id": 8, "topic": "auxiliary-verbs",
        "question": "Choose the correct sentence.",
        "choices": ["Did she went home?", "Did she goes home?", "Did she go home?", "Does she went home?"],
        "answer": 2,
        "explanation": "Setelah did, main verb kembali ke base form (V1), yaitu go.",
        "wrong_explanation": "Did sudah menandai bentuk lampau, sehingga verb utama tidak perlu diubah menjadi V2 atau ditambah -s.",
    },
    {
        "id": 9, "topic": "subject-verb-agreement",
        "question": "My sister ___ English every evening.",
        "choices": ["study", "studies", "studying", "are study"],
        "answer": 1,
        "explanation": "My sister adalah subject tunggal orang ketiga. Study berubah menjadi studies.",
        "wrong_explanation": "Dalam Simple Present, subject tunggal orang ketiga memakai verb -s/-es. Bentuk studying membutuhkan auxiliary be.",
    },
    {
        "id": 10, "topic": "subject-verb-agreement",
        "question": "Everyone ___ a chance to learn.",
        "choices": ["have", "are having", "has", "were"],
        "answer": 2,
        "explanation": "Everyone dianggap singular, sehingga menggunakan has.",
        "wrong_explanation": "Everyone secara tata bahasa diperlakukan sebagai singular meskipun maknanya merujuk pada banyak orang.",
    },
    {
        "id": 11, "topic": "articles",
        "question": "She waited for ___ hour.",
        "choices": ["a", "an", "the", "no article"],
        "answer": 1,
        "explanation": "Hour diawali bunyi vokal karena huruf h tidak dilafalkan, sehingga menggunakan an.",
        "wrong_explanation": "Pemilihan a/an didasarkan pada bunyi awal kata, bukan sekadar huruf pertama.",
    },
    {
        "id": 12, "topic": "articles",
        "question": "I saw a cat. ___ cat was sleeping.",
        "choices": ["A", "An", "The", "No article"],
        "answer": 2,
        "explanation": "Pada kalimat kedua, cat sudah disebutkan sehingga menjadi spesifik. Gunakan the.",
        "wrong_explanation": "A/an biasanya memperkenalkan singular countable noun yang belum spesifik. Di sini kucingnya sudah diketahui.",
    },
    {
        "id": 13, "topic": "prepositions",
        "question": "The meeting starts ___ Monday.",
        "choices": ["in", "at", "on", "to"],
        "answer": 2,
        "explanation": "Gunakan on untuk hari dan tanggal, misalnya on Monday atau on 12 June.",
        "wrong_explanation": "In digunakan untuk periode seperti bulan/tahun; at untuk waktu spesifik seperti at 7 p.m.",
    },
    {
        "id": 14, "topic": "prepositions",
        "question": "My birthday is ___ July.",
        "choices": ["at", "on", "in", "by"],
        "answer": 2,
        "explanation": "Gunakan in untuk bulan, tahun, musim, dan periode yang lebih panjang.",
        "wrong_explanation": "At biasanya untuk waktu spesifik dan on untuk hari atau tanggal.",
    },
    {
        "id": 15, "topic": "modal-verbs",
        "question": "You should ___ your homework.",
        "choices": ["finishes", "finished", "finish", "finishing"],
        "answer": 2,
        "explanation": "Modal should diikuti base form (V1), yaitu finish.",
        "wrong_explanation": "Setelah modal, jangan menambahkan -s, -ed, atau -ing pada main verb dalam pola dasar.",
    },
    {
        "id": 16, "topic": "modal-verbs",
        "question": "Which modal is commonly used to give advice?",
        "choices": ["Should", "Mustn't", "Might", "Would"],
        "answer": 0,
        "explanation": "Should umum digunakan untuk memberikan saran atau rekomendasi.",
        "wrong_explanation": "Mustn't menyatakan larangan; might menyatakan kemungkinan. Would memiliki beberapa fungsi lain.",
    },
    {
        "id": 17, "topic": "question-forms-and-tags",
        "question": "Where ___ your parents live?",
        "choices": ["does", "do", "are", "is"],
        "answer": 1,
        "explanation": "Your parents adalah subject jamak. Pertanyaan Simple Present verbal menggunakan do.",
        "wrong_explanation": "Does digunakan untuk subject tunggal orang ketiga. Are/is digunakan pada struktur dengan be.",
    },
    {
        "id": 18, "topic": "question-forms-and-tags",
        "question": "You are a student, ___?",
        "choices": ["are you", "do you", "aren't you", "don't you"],
        "answer": 2,
        "explanation": "Pernyataan positif dengan are biasanya diikuti tag negatif aren't you.",
        "wrong_explanation": "Question tag mengikuti auxiliary dalam pernyataan. Karena kalimat menggunakan are, tag juga menggunakan are.",
    },
    {
        "id": 19, "topic": "active-and-passive-voice",
        "question": "The room ___ every day.",
        "choices": ["cleans", "is cleaned", "cleaned", "is cleaning"],
        "answer": 1,
        "explanation": "Kalimat pasif Simple Present memakai am/is/are + V3. Room adalah singular, jadi gunakan is cleaned.",
        "wrong_explanation": "Passive voice membutuhkan be + V3. 'Is cleaning' adalah bentuk continuous aktif untuk subject yang melakukan tindakan.",
    },
    {
        "id": 20, "topic": "active-and-passive-voice",
        "question": "Choose the correct passive form of 'Mira wrote the letter.'",
        "choices": ["The letter is written by Mira.", "The letter was written by Mira.", "The letter wrote by Mira.", "The letter has wrote by Mira."],
        "answer": 1,
        "explanation": "Kalimat aktif menggunakan Simple Past (wrote). Bentuk pasifnya adalah was/were + V3, yaitu was written.",
        "wrong_explanation": "Past Simple passive memakai was/were + V3. Written adalah V3 dari write.",
    },
    {
        "id": 21, "topic": "elliptical-sentences",
        "question": "I am tired, and so ___ she.",
        "choices": ["do", "is", "does", "has"],
        "answer": 1,
        "explanation": "Kalimat pertama menggunakan am. Untuk subject she, auxiliary be yang sesuai adalah is.",
        "wrong_explanation": "Pola so + auxiliary + subject menggunakan auxiliary yang sesuai dengan kalimat sebelumnya.",
    },
    {
        "id": 22, "topic": "elliptical-sentences",
        "question": "He doesn't like tea, and I don't ___ .",
        "choices": ["too", "either", "so", "neither"],
        "answer": 1,
        "explanation": "Either digunakan di akhir kalimat negatif untuk menyatakan persetujuan negatif.",
        "wrong_explanation": "Too umumnya digunakan pada persetujuan positif. So dan neither membutuhkan susunan kalimat yang berbeda.",
    },
]


# ---------------------------------------------------------------------
# 3. DATABASE
# ---------------------------------------------------------------------

@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Membuka koneksi SQLite dan selalu menutupnya setelah selesai digunakan."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    with get_db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                topic_slug TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                device_id TEXT
            )
            """
        )
        # Migrasi untuk database lama yang belum punya kolom device_id.
        columns = [row["name"] for row in connection.execute("PRAGMA table_info(quiz_attempts)")]
        if "device_id" not in columns:
            connection.execute("ALTER TABLE quiz_attempts ADD COLUMN device_id TEXT")
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_attempts_device ON quiz_attempts(device_id, id)"
        )


def get_device_id() -> str:
    """ID acak per browser, disimpan di session bertanda tangan (cookie)."""
    if "device_id" not in session:
        session["device_id"] = uuid.uuid4().hex
    session.permanent = True
    return session["device_id"]


# Initialize SQLite tables on import so Gunicorn/production can serve the app.
init_db()


# ---------------------------------------------------------------------
# 4. SHARED PAGE DESIGN
# ---------------------------------------------------------------------

BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ page_title }} | TENSIFY</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600;700&family=Nunito:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        :root {
            --pink: #F4B8CD;
            --pink-dark: #D982A5;
            --pink-light: #FFF0F5;
            --teal: #75BDB2;
            --teal-dark: #397F77;
            --teal-light: #E9F7F4;
            --cream: #FFFAF6;
            --ink: #3D5552;
            --muted: #7E9290;
            --white: #FFFFFF;
            --line: #E8EFEC;
            --shadow: 0 12px 35px rgba(61, 85, 82, .08);
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            background: var(--cream);
            color: var(--ink);
            font-family: 'Nunito', sans-serif;
            line-height: 1.65;
        }
        a { color: inherit; text-decoration: none; }
        .nav {
            position: sticky; top: 0; z-index: 20;
            background: rgba(255,250,246,.94);
            backdrop-filter: blur(14px);
            border-bottom: 1px solid var(--line);
        }
        .nav-inner {
            max-width: 1120px; margin: auto; padding: 13px 24px;
            display: flex; align-items: center; justify-content: space-between; gap: 18px;
        }
        .brand {
            font-family: 'Fredoka', sans-serif; font-weight: 700;
            font-size: 27px; letter-spacing: .5px; color: var(--teal-dark);
        }
        .brand span { color: var(--pink-dark); }
        .nav-links { display: flex; gap: 22px; align-items: center; flex-wrap: wrap; }
        .nav-links a { font-weight: 800; font-size: 14px; color: var(--muted); }
        .nav-links a:hover { color: var(--teal-dark); }
        .container { max-width: 1120px; margin: auto; padding: 34px 24px 70px; }
        .hero {
            border-radius: 28px; padding: 42px;
            background: linear-gradient(120deg, var(--teal-light), #FFF0F5);
            display: grid; grid-template-columns: 1.4fr .6fr; gap: 25px; align-items: center;
            overflow: hidden;
        }
        .eyebrow {
            display: inline-block; background: var(--white); color: var(--teal-dark);
            border-radius: 99px; padding: 6px 13px; font-size: 12px;
            font-weight: 900; letter-spacing: 1px; text-transform: uppercase;
        }
        h1, h2, h3, h4 { font-family: 'Fredoka', sans-serif; line-height: 1.2; }
        h1 { font-size: clamp(34px, 5vw, 54px); margin: 15px 0 12px; }
        h2 { font-size: 30px; margin: 0 0 12px; }
        h3 { font-size: 21px; margin: 0 0 8px; }
        p { margin-top: 0; }
        .hero p { max-width: 650px; color: #627875; font-size: 17px; }
        .hero-art {
            min-height: 175px; display: grid; place-items: center;
            font-family: 'Fredoka', sans-serif; font-size: 65px; font-weight: 700;
            color: var(--teal-dark); transform: rotate(4deg);
        }
        .hero-art span {
            background: white; border: 5px solid var(--pink);
            border-radius: 28px; padding: 25px 32px; box-shadow: var(--shadow);
        }
        .btn {
            display: inline-flex; justify-content: center; align-items: center;
            border: 0; border-radius: 14px; padding: 11px 18px;
            background: var(--teal-dark); color: white; font: 800 14px 'Nunito', sans-serif;
            cursor: pointer; transition: .2s ease;
        }
        .btn:hover { transform: translateY(-2px); filter: brightness(1.04); }
        .btn-pink { background: var(--pink-dark); }
        .btn-light { background: white; color: var(--teal-dark); border: 1px solid var(--line); }
        .section-head {
            display: flex; justify-content: space-between; align-items: end;
            gap: 18px; margin: 38px 0 18px;
        }
        .section-head p { color: var(--muted); margin: 0; }
        .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 17px; }
        .card {
            background: white; border: 1px solid var(--line); border-radius: 20px;
            padding: 21px; box-shadow: 0 5px 18px rgba(61,85,82,.035);
        }
        .topic-card { display: flex; flex-direction: column; min-height: 215px; }
        .topic-top { display: flex; justify-content: space-between; gap: 10px; margin-bottom: 13px; }
        .number {
            width: 35px; height: 35px; border-radius: 12px; display: grid; place-items: center;
            background: var(--pink-light); color: var(--pink-dark); font-weight: 900;
        }
        .level {
            color: var(--teal-dark); background: var(--teal-light); border-radius: 99px;
            padding: 4px 10px; font-size: 11px; font-weight: 900; height: fit-content;
        }
        .topic-card p { color: var(--muted); font-size: 14px; flex: 1; }
        .topic-card .btn { align-self: flex-start; }
        .muted { color: var(--muted); }
        .breadcrumb { color: var(--muted); font-size: 13px; margin-bottom: 20px; }
        .lesson-head {
            padding: 30px; border-radius: 24px; background: var(--teal-light);
            border: 1px solid #D9EFEB; margin-bottom: 20px;
        }
        .lesson-head h1 { font-size: clamp(32px, 4vw, 44px); margin: 12px 0; }
        .lesson-layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 20px; align-items: start; }
        .lesson-section { margin-bottom: 16px; }
        .lesson-section p { color: #607572; }
        .example {
            background: var(--pink-light); border-left: 4px solid var(--pink-dark);
            padding: 12px 15px; border-radius: 0 12px 12px 0; margin: 9px 0;
        }
        .example strong { display: block; }
        .formula {
            background: #F2F8F6; border: 1px dashed var(--teal);
            padding: 17px; border-radius: 15px; font-weight: 900; color: var(--teal-dark);
            margin: 14px 0;
        }
        .mistake {
            background: #FFF8F2; border: 1px solid #F5E8DA;
            border-radius: 14px; padding: 13px; margin: 10px 0;
        }
        .wrong { color: #B66A70; text-decoration: line-through; }
        .correct { color: var(--teal-dark); font-weight: 900; }
        .sidebar { position: sticky; top: 88px; }
        .sidebar a { display: block; padding: 8px 0; color: var(--muted); font-size: 14px; font-weight: 800; }
        .sidebar a:hover { color: var(--teal-dark); }
        .question { margin: 16px 0; }
        .choice {
            display: block; border: 1px solid var(--line); border-radius: 12px;
            padding: 10px 13px; margin: 8px 0; cursor: pointer; background: white;
        }
        .choice:hover { border-color: var(--teal); background: var(--teal-light); }
        .choice input { margin-right: 8px; accent-color: var(--teal-dark); }
        input[type=text] {
            width: 100%; padding: 12px 14px; border: 1px solid var(--line);
            border-radius: 12px; font: inherit; margin: 7px 0 14px;
        }
        .feedback-good { border-left: 4px solid var(--teal); background: var(--teal-light); }
        .feedback-bad { border-left: 4px solid var(--pink-dark); background: var(--pink-light); }
        .feedback-good, .feedback-bad { border-radius: 0 14px 14px 0; padding: 15px; margin: 12px 0; }
        .score { font: 700 48px 'Fredoka', sans-serif; color: var(--teal-dark); }
        .table-wrap { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; background: white; border-radius: 15px; overflow: hidden; }
        th, td { padding: 13px; border-bottom: 1px solid var(--line); text-align: left; }
        th { background: var(--teal-light); color: var(--teal-dark); }
        footer { border-top: 1px solid var(--line); padding: 25px; text-align: center; color: var(--muted); font-size: 13px; }
        @media (max-width: 800px) {
            .hero { grid-template-columns: 1fr; padding: 28px; }
            .hero-art { min-height: 100px; font-size: 44px; }
            .grid { grid-template-columns: repeat(2, 1fr); }
            .lesson-layout { grid-template-columns: 1fr; }
            .sidebar { position: static; }
        }
        @media (max-width: 560px) {
            .nav-inner { padding: 12px 16px; align-items: flex-start; flex-direction: column; }
            .nav-links { gap: 14px; }
            .container { padding: 23px 16px 50px; }
            .grid { grid-template-columns: 1fr; }
            .hero { padding: 23px; }
            .section-head { align-items: flex-start; flex-direction: column; }
        }
    </style>
</head>
<body>
    <nav class="nav">
        <div class="nav-inner">
            <a class="brand" href="{{ url_for('home') }}">TEN<span>SIFY</span></a>
            <div class="nav-links">
                <a href="{{ url_for('home') }}">Home</a>
                <a href="{{ url_for('grammar_index') }}">Grammar</a>
                <a href="{{ url_for('tenses_index') }}">16 Tenses</a>
                <a href="{{ url_for('verbs_index') }}">Verbs</a>
                <a href="{{ url_for('practice_hub') }}">Practice</a>
                <a href="{{ url_for('about') }}">About</a>
                <a href="{{ url_for('progress') }}">Progress</a>
            </div>
        </div>
    </nav>
    <main class="container">
        {{ content|safe }}
    </main>
    <footer>
        <strong>TENSIFY</strong> · Learning English Together!<br>
        Learn step by step, practice with confidence.
    </footer>
</body>
</html>
"""


def page(template: str, page_title: str, **context: Any) -> str:
    body = render_template_string(template, **context)
    return render_template_string(
        BASE_TEMPLATE,
        page_title=page_title,
        content=body,
    )


# ---------------------------------------------------------------------
# 5. ROUTES
# ---------------------------------------------------------------------

@app.route("/")
def home():
    template = """
    <section class="hero">
        <div>
            <span class="eyebrow">Welcome to TENSIFY</span>
            <h1>Learn English, one step at a time.</h1>
            <p>
                Build your English foundation through clear grammar lessons,
                simple examples, and practice questions with explanations.
            </p>
            <a class="btn" href="{{ url_for('practice_hub') }}">Open Practice Hub</a>
            <a class="btn btn-light" href="{{ url_for('grammar_index') }}">Explore Grammar Notes</a>
            <a class="btn btn-light" href="{{ url_for('tenses_index') }}">16 English Tenses</a>
        </div>
        <div class="hero-art"><span>T!</span></div>
    </section>

    <div class="section-head">
        <div>
            <h2>Your learning roadmap</h2>
            <p>Start with the basics and move forward at your own pace.</p>
        </div>
        <a class="btn btn-light" href="{{ url_for('grammar_index') }}">See all topics</a>
    </div>
    <section class="grid">
        {% for topic in topics[:3] %}
        <article class="card topic-card">
            <div class="topic-top">
                <span class="number">{{ topic.number }}</span>
                <span class="level">{{ topic.level }}</span>
            </div>
            <h3>{{ topic.title }}</h3>
            <p>{{ topic.description }}</p>
            <a class="btn btn-light" href="{{ url_for('grammar_detail', slug=topic.slug) }}">Start lesson →</a>
        </article>
        {% endfor %}
    </section>
    """
    return page(template, "Home", topics=GRAMMAR_TOPICS)


@app.route("/grammar")
def grammar_index():
    template = """
    <div class="breadcrumb">Home / Grammar Notes</div>
    <section class="lesson-head">
        <span class="eyebrow">Learning roadmap · 11 topics</span>
        <h1>Grammar Notes</h1>
        <p class="muted">
            Learn English grammar in order, from the basic building blocks
            to more advanced sentence structures.
        </p>
    </section>
    <div class="section-head">
        <div>
            <h2>Choose your next lesson</h2>
            <p>Disarankan belajar sesuai urutan nomor agar fondasimu kuat.</p>
        </div>
    </div>
    <section class="grid">
        {% for topic in topics %}
        <article class="card topic-card">
            <div class="topic-top">
                <span class="number">{{ topic.number }}</span>
                <span class="level">{{ topic.level }}</span>
            </div>
            <h3>{{ topic.title }}</h3>
            <p>{{ topic.description }}</p>
            <a class="btn btn-light" href="{{ url_for('grammar_detail', slug=topic.slug) }}">Learn this topic →</a>
        </article>
        {% endfor %}
    </section>
    """
    return page(template, "Grammar Notes", topics=GRAMMAR_TOPICS)


@app.route("/grammar/<slug>")
def grammar_detail(slug: str):
    topic = next((item for item in GRAMMAR_TOPICS if item["slug"] == slug), None)
    if topic is None:
        abort(404)

    previous_topic = GRAMMAR_TOPICS[topic["number"] - 2] if topic["number"] > 1 else None
    next_topic = GRAMMAR_TOPICS[topic["number"]] if topic["number"] < len(GRAMMAR_TOPICS) else None
    topic_questions = [q for q in QUESTIONS if q["topic"] == slug]

    template = """
    <div class="breadcrumb">
        <a href="{{ url_for('home') }}">Home</a> /
        <a href="{{ url_for('grammar_index') }}">Grammar Notes</a> /
        {{ topic.title }}
    </div>
    <section class="lesson-head">
        <span class="eyebrow">Topic {{ topic.number }} of 11 · {{ topic.level }}</span>
        <h1>{{ topic.title }}</h1>
        <p>{{ topic.description }}</p>
    </section>

    <div class="lesson-layout">
        <div>
            <section class="card lesson-section">
                <h2>Understanding the topic</h2>
                <p>{{ topic.intro }}</p>
            </section>

            {% for section in topic.sections %}
            <section class="card lesson-section">
                <h3>{{ section.heading }}</h3>
                <p>{{ section.body }}</p>
                <strong>Examples:</strong>
                {% for example in section.examples %}
                <div class="example">{{ example }}</div>
                {% endfor %}
            </section>
            {% endfor %}

            <section class="card lesson-section">
                <h2>Sentence pattern</h2>
                <div class="formula">{{ topic.formula }}</div>
                <h3>Example sentences</h3>
                {% for english, indo in topic.examples %}
                <div class="example">
                    <strong>{{ english }}</strong>
                    <span>{{ indo }}</span>
                </div>
                {% endfor %}
            </section>

            <section class="card lesson-section">
                <h2>Common mistakes</h2>
                <p class="muted">Perhatikan kesalahan berikut agar tidak mengulanginya.</p>
                {% for wrong, correct, reason in topic.common_mistakes %}
                <div class="mistake">
                    <div class="wrong">{{ wrong }}</div>
                    <div class="correct">{{ correct }}</div>
                    <small>{{ reason }}</small>
                </div>
                {% endfor %}
            </section>

            <section class="card lesson-section">
                <h2>Learning tip</h2>
                <p>{{ topic.study_tip }}</p>
            </section>

            <section class="card">
                <h2>Ready to practice?</h2>
                <p class="muted">Uji pemahamanmu melalui soal yang dilengkapi pembahasan.</p>
                <a class="btn" href="{{ url_for('quiz', slug=topic.slug) }}">Practice this topic →</a>
            </section>

            <div style="display:flex;justify-content:space-between;gap:10px;margin-top:18px;flex-wrap:wrap">
                {% if previous_topic %}
                <a class="btn btn-light" href="{{ url_for('grammar_detail', slug=previous_topic.slug) }}">← Previous topic</a>
                {% else %}<span></span>{% endif %}
                {% if next_topic %}
                <a class="btn" href="{{ url_for('grammar_detail', slug=next_topic.slug) }}">Next topic →</a>
                {% else %}
                <a class="btn" href="{{ url_for('grammar_index') }}">Back to topics</a>
                {% endif %}
            </div>
        </div>

        <aside class="card sidebar">
            <h3>Learning roadmap</h3>
            <p class="muted" style="font-size:13px">Pilih topik lain kapan saja.</p>
            {% for item in all_topics %}
            <a href="{{ url_for('grammar_detail', slug=item.slug) }}">
                {{ "%02d"|format(item.number) }} · {{ item.title }}
            </a>
            {% endfor %}
        </aside>
    </div>
    """
    return page(
        template,
        topic["title"],
        topic=topic,
        all_topics=GRAMMAR_TOPICS,
        previous_topic=previous_topic,
        next_topic=next_topic,
        questions=topic_questions,
    )


@app.route("/quiz/<slug>", methods=["GET", "POST"])
def quiz(slug: str):
    topic = next((item for item in GRAMMAR_TOPICS if item["slug"] == slug), None)
    if topic is None:
        abort(404)

    topic_questions = [q for q in QUESTIONS if q["topic"] == slug]

    if request.method == "POST":
        student_name = request.form.get("student_name", "").strip()[:50] or "Guest"
        answers: dict[str, int | None] = {}
        score = 0

        for question in topic_questions:
            raw_answer = request.form.get(f"question_{question['id']}")
            try:
                selected = int(raw_answer) if raw_answer is not None else None
            except (TypeError, ValueError):
                selected = None

            # Abaikan indeks jawaban yang tidak sesuai dengan pilihan soal.
            if selected is not None and not 0 <= selected < len(question["choices"]):
                selected = None

            answers[str(question["id"])] = selected
            if selected == question["answer"]:
                score += 1

        with get_db() as connection:
            connection.execute(
                """
                INSERT INTO quiz_attempts
                (student_name, topic_slug, score, total, created_at, device_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    student_name,
                    slug,
                    score,
                    len(topic_questions),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    get_device_id(),
                ),
            )

        # Hasil disimpan dalam session bertanda tangan, bukan dikirim lewat URL.
        session["last_quiz_result"] = {
            "slug": slug,
            "student": student_name,
            "score": score,
            "total": len(topic_questions),
            "answers": answers,
        }
        return redirect(url_for("quiz_result", slug=slug))

    template = """
    <div class="breadcrumb">
        <a href="{{ url_for('grammar_index') }}">Grammar Notes</a> / Practice / {{ topic.title }}
    </div>
    <section class="lesson-head">
        <span class="eyebrow">Practice session</span>
        <h1>{{ topic.title }}</h1>
        <p>Jawab semua pertanyaan. Setelah dikirim, kamu akan mendapatkan nilai dan pembahasan.</p>
    </section>
    <form method="POST" class="card">
        <label for="student_name"><strong>Your name</strong></label>
        <input id="student_name" name="student_name" type="text" maxlength="50" placeholder="Enter your name (optional)">
        {% for q in questions %}
        <div class="question">
            <h3>{{ loop.index }}. {{ q.question }}</h3>
            {% for choice in q.choices %}
            <label class="choice">
                <input type="radio" name="question_{{ q.id }}" value="{{ loop.index0 }}" required>
                {{ choice }}
            </label>
            {% endfor %}
        </div>
        {% endfor %}
        <button class="btn" type="submit">Submit answers</button>
    </form>
    """
    return page(template, "Practice", topic=topic, questions=topic_questions)


@app.route("/result/<slug>")
def quiz_result(slug: str):
    topic = next((item for item in GRAMMAR_TOPICS if item["slug"] == slug), None)
    if topic is None:
        abort(404)

    result = session.get("last_quiz_result")
    if not result or result.get("slug") != slug:
        return redirect(url_for("quiz", slug=slug))

    student = result.get("student", "Guest")
    score = int(result.get("score", 0))
    total = int(result.get("total", 0))
    topic_questions = [q for q in QUESTIONS if q["topic"] == slug]
    answers = result.get("answers", {})
    review = []

    for question in topic_questions:
        selected = answers.get(str(question["id"]))
        valid_selection = (
            isinstance(selected, int)
            and 0 <= selected < len(question["choices"])
        )
        review.append({
            "question": question,
            "selected": selected if valid_selection else None,
            "selected_text": question["choices"][selected] if valid_selection else "Not answered",
            "is_correct": valid_selection and selected == question["answer"],
        })

    percentage = round((score / total) * 100) if total else 0
    if percentage >= 80:
        message = "Great work! Kamu sudah memahami dasar materi ini. Coba lanjut ke topik berikutnya."
    elif percentage >= 60:
        message = "Good effort! Baca kembali bagian yang masih membingungkan, lalu coba latihan lagi."
    else:
        message = "Tidak apa-apa. Pelajari kembali materi yang direkomendasikan di setiap pembahasan, lalu ulangi latihan."

    template = """
    <div class="breadcrumb"><a href="{{ url_for('grammar_index') }}">Grammar Notes</a> / Quiz Result</div>
    <section class="lesson-head">
        <span class="eyebrow">Practice completed</span>
        <h1>Quiz result</h1>
        <p>{{ student }}, berikut hasil latihanmu untuk {{ topic.title }}.</p>
        <div class="score">{{ score }} / {{ total }}</div>
        <strong>{{ percentage }}%</strong>
        <p>{{ message }}</p>
        <a class="btn" href="{{ url_for('quiz', slug=topic.slug) }}">Try again</a>
        <a class="btn btn-light" href="{{ url_for('grammar_detail', slug=topic.slug) }}">Review lesson</a>
    </section>

    <div class="section-head">
        <div><h2>Answer review</h2><p>Periksa jawaban dan pelajari alasan di balik setiap jawaban.</p></div>
    </div>
    {% for item in review %}
    <section class="card" style="margin-bottom:14px">
        <div style="display:flex;justify-content:space-between;gap:10px;align-items:center">
            <h3>Question {{ loop.index }}</h3>
            {% if item.is_correct %}<span class="level">Correct</span>
            {% else %}<span class="level" style="background:#FFF0F5;color:#B66A70">Needs review</span>{% endif %}
        </div>
        <p><strong>{{ item.question.question }}</strong></p>
        <p class="muted">Your answer: {{ item.selected_text }}</p>
        <p class="correct">Correct answer: {{ item.question.choices[item.question.answer] }}</p>
        <div class="{{ 'feedback-good' if item.is_correct else 'feedback-bad' }}">
            <strong>Explanation</strong><br>{{ item.question.explanation }}
            {% if not item.is_correct %}
            <p><strong>Why your answer needs correction:</strong><br>{{ item.question.wrong_explanation }}</p>
            {% endif %}
        </div>
        <div class="card" style="background:#F5FAF8;box-shadow:none">
            <strong>Where should you study?</strong>
            <p class="muted" style="margin:5px 0 12px">Review {{ topic.title }} to strengthen this concept.</p>
            <a class="btn btn-light" href="{{ url_for('grammar_detail', slug=topic.slug) }}">Study {{ topic.title }} →</a>
        </div>
    </section>
    {% endfor %}
    """
    return page(
        template, "Quiz Result", topic=topic, student=student, score=score,
        total=total, percentage=percentage, message=message, review=review,
    )


@app.route("/progress")
def progress():
    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT student_name, topic_slug, score, total, created_at
            FROM quiz_attempts
            WHERE device_id = ?
            ORDER BY id DESC
            LIMIT 100
            """,
            (get_device_id(),),
        ).fetchall()

    attempts = []
    for row in rows:
        topic = next((t for t in GRAMMAR_TOPICS if t["slug"] == row["topic_slug"]), None)
        practice_titles = {
            "practice-tenses": "16 Tenses Practice",
            "practice-verbs": "Irregular Verbs Practice",
            "practice-mixed": "Mixed Practice",
        }
        attempts.append(
            {
                "student_name": row["student_name"],
                "topic_title": topic["title"] if topic else practice_titles.get(row["topic_slug"], row["topic_slug"]),
                "score": row["score"],
                "total": row["total"],
                "percentage": round((row["score"] / row["total"]) * 100) if row["total"] else 0,
                "created_at": row["created_at"],
            }
        )

    template = """
    <div class="breadcrumb">Home / My Progress</div>
    <section class="lesson-head">
        <span class="eyebrow">Keep learning</span>
        <h1>Learning Progress</h1>
        <p>Riwayat latihan dari browser ini. Hasil dari browser atau perangkat lain tidak ditampilkan di sini.</p>
    </section>
    <section class="card">
        <h2>Quiz history</h2>
        {% if attempts %}
        <div class="table-wrap">
            <table>
                <thead>
                    <tr><th>Student</th><th>Topic</th><th>Score</th><th>Result</th><th>Date</th></tr>
                </thead>
                <tbody>
                {% for item in attempts %}
                    <tr>
                        <td>{{ item.student_name }}</td>
                        <td>{{ item.topic_title }}</td>
                        <td>{{ item.score }} / {{ item.total }}</td>
                        <td>{{ item.percentage }}%</td>
                        <td>{{ item.created_at }}</td>
                    </tr>
                {% endfor %}
                </tbody>
            </table>
        </div>
        {% else %}
            <p class="muted">Belum ada hasil latihan. Kerjakan quiz dari salah satu materi untuk mulai menyimpan progress.</p>
            <a class="btn" href="{{ url_for('grammar_index') }}">Explore lessons</a>
        {% endif %}
    </section>
    """
    return page(template, "My Progress", attempts=attempts)


@app.errorhandler(404)
def not_found(_error):
    template = """
    <section class="lesson-head">
        <span class="eyebrow">404 · Page not found</span>
        <h1>Oops, this page is missing.</h1>
        <p class="muted">Halaman yang kamu cari tidak ditemukan.</p>
        <a class="btn" href="{{ url_for('home') }}">Back to home</a>
    </section>
    """
    return page(template, "Page Not Found"), 404




# ---------------------------------------------------------------------
# 7. EXPANDED LEARNING CONTENT: 16 ENGLISH TENSES
# ---------------------------------------------------------------------
# The records below are used by the Tenses index and individual lesson
# pages. Each lesson includes usage, sentence patterns, examples, and
# signal words. Some continuous-perfect nominal forms are uncommon;
# the lesson notes explain that the forms are generally verbal.

TENSES: list[dict[str, Any]] = [{'number': 1,
  'slug': 'simple-present',
  'name': 'Simple Present',
  'group': 'Present',
  'use': 'Kebiasaan, fakta umum, dan jadwal tetap.',
  'positive': 'S + V1(s/es)',
  'negative': 'S + do/does + not + V1',
  'question': 'Do/Does + S + V1?',
  'nominal': 'S + am/is/are + complement',
  'example': 'She studies every day.',
  'translation': 'Dia belajar setiap hari.',
  'signals': ['always', 'usually', 'often', 'sometimes', 'every day'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 2,
  'slug': 'present-continuous',
  'name': 'Present Continuous',
  'group': 'Present',
  'use': 'Kegiatan yang sedang berlangsung atau situasi sementara.',
  'positive': 'S + am/is/are + V-ing',
  'negative': 'S + am/is/are + not + V-ing',
  'question': 'Am/Is/Are + S + V-ing?',
  'nominal': 'S + am/is/are + being + complement (rare/context-specific)',
  'example': 'They are studying now.',
  'translation': 'Mereka sedang belajar sekarang.',
  'signals': ['now', 'right now', 'at the moment', 'currently'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 3,
  'slug': 'present-perfect',
  'name': 'Present Perfect',
  'group': 'Present',
  'use': 'Pengalaman atau tindakan lampau yang berkaitan dengan keadaan sekarang.',
  'positive': 'S + have/has + V3',
  'negative': 'S + have/has + not + V3',
  'question': 'Have/Has + S + V3?',
  'nominal': 'S + have/has + been + complement',
  'example': 'I have finished my homework.',
  'translation': 'Saya sudah menyelesaikan PR saya.',
  'signals': ['already', 'yet', 'just', 'ever', 'never', 'since', 'for'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 4,
  'slug': 'present-perfect-continuous',
  'name': 'Present Perfect Continuous',
  'group': 'Present',
  'use': 'Kegiatan yang dimulai di masa lalu dan masih berlangsung atau baru saja berhenti '
         'dengan dampak sekarang.',
  'positive': 'S + have/has + been + V-ing',
  'negative': 'S + have/has + not + been + V-ing',
  'question': 'Have/Has + S + been + V-ing?',
  'nominal': 'Umumnya memakai bentuk verbal; bentuk nominal tidak lazim.',
  'example': 'She has been reading for an hour.',
  'translation': 'Dia sudah membaca selama satu jam.',
  'signals': ['for', 'since', 'all day', 'lately', 'recently'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 5,
  'slug': 'simple-past',
  'name': 'Simple Past',
  'group': 'Past',
  'use': 'Kegiatan yang selesai pada waktu lampau.',
  'positive': 'S + V2',
  'negative': 'S + did + not + V1',
  'question': 'Did + S + V1?',
  'nominal': 'S + was/were + complement',
  'example': 'We visited Bali last year.',
  'translation': 'Kami mengunjungi Bali tahun lalu.',
  'signals': ['yesterday', 'last week', 'ago', 'in 2020'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 6,
  'slug': 'past-continuous',
  'name': 'Past Continuous',
  'group': 'Past',
  'use': 'Kegiatan yang sedang berlangsung pada waktu tertentu di masa lalu.',
  'positive': 'S + was/were + V-ing',
  'negative': 'S + was/were + not + V-ing',
  'question': 'Was/Were + S + V-ing?',
  'nominal': 'S + was/were + being + complement (limited use)',
  'example': 'I was studying at eight last night.',
  'translation': 'Saya sedang belajar pukul delapan tadi malam.',
  'signals': ['while', 'when', 'at that time', 'at 8 p.m.'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 7,
  'slug': 'past-perfect',
  'name': 'Past Perfect',
  'group': 'Past',
  'use': 'Kegiatan yang sudah selesai sebelum kejadian lain di masa lalu.',
  'positive': 'S + had + V3',
  'negative': 'S + had + not + V3',
  'question': 'Had + S + V3?',
  'nominal': 'S + had + been + complement',
  'example': 'They had left before I arrived.',
  'translation': 'Mereka sudah pergi sebelum saya tiba.',
  'signals': ['before', 'after', 'by the time', 'already'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 8,
  'slug': 'past-perfect-continuous',
  'name': 'Past Perfect Continuous',
  'group': 'Past',
  'use': 'Menekankan durasi kegiatan sebelum titik atau kejadian tertentu di masa lalu.',
  'positive': 'S + had + been + V-ing',
  'negative': 'S + had + not + been + V-ing',
  'question': 'Had + S + been + V-ing?',
  'nominal': 'Umumnya memakai bentuk verbal; bentuk nominal tidak lazim.',
  'example': 'He had been waiting for two hours.',
  'translation': 'Dia sudah menunggu selama dua jam.',
  'signals': ['for', 'since', 'before', 'until then'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 9,
  'slug': 'simple-future',
  'name': 'Simple Future',
  'group': 'Future',
  'use': 'Prediksi, keputusan spontan, janji, atau tindakan di masa depan.',
  'positive': 'S + will + V1',
  'negative': 'S + will + not + V1',
  'question': 'Will + S + V1?',
  'nominal': 'S + will + be + complement',
  'example': 'I will call you tomorrow.',
  'translation': 'Saya akan meneleponmu besok.',
  'signals': ['tomorrow', 'next week', 'soon', 'later'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 10,
  'slug': 'future-continuous',
  'name': 'Future Continuous',
  'group': 'Future',
  'use': 'Kegiatan yang akan sedang berlangsung pada waktu tertentu di masa depan.',
  'positive': 'S + will + be + V-ing',
  'negative': 'S + will + not + be + V-ing',
  'question': 'Will + S + be + V-ing?',
  'nominal': 'S + will + be + being + complement (very uncommon)',
  'example': 'This time tomorrow, I will be travelling.',
  'translation': 'Besok pada jam ini, saya akan sedang bepergian.',
  'signals': ['this time tomorrow', 'at 9 tomorrow'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 11,
  'slug': 'future-perfect',
  'name': 'Future Perfect',
  'group': 'Future',
  'use': 'Kegiatan yang diperkirakan sudah selesai sebelum batas waktu di masa depan.',
  'positive': 'S + will + have + V3',
  'negative': 'S + will + not + have + V3',
  'question': 'Will + S + have + V3?',
  'nominal': 'S + will + have + been + complement',
  'example': 'She will have finished by Friday.',
  'translation': 'Dia akan sudah selesai pada hari Jumat.',
  'signals': ['by', 'by the time', 'before', 'by Friday'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 12,
  'slug': 'future-perfect-continuous',
  'name': 'Future Perfect Continuous',
  'group': 'Future',
  'use': 'Menekankan durasi kegiatan sampai titik tertentu di masa depan.',
  'positive': 'S + will + have + been + V-ing',
  'negative': 'S + will + not + have + been + V-ing',
  'question': 'Will + S + have + been + V-ing?',
  'nominal': 'Bentuk nominal tidak lazim; fokus pada durasi kegiatan.',
  'example': 'By June, I will have been working here for a year.',
  'translation': 'Pada bulan Juni, saya akan sudah bekerja di sini selama setahun.',
  'signals': ['for', 'by', 'by the time'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 13,
  'slug': 'past-future-simple',
  'name': 'Simple Past Future',
  'group': 'Past Future',
  'use': 'Rencana atau prediksi dari sudut pandang masa lalu.',
  'positive': 'S + would + V1',
  'negative': 'S + would + not + V1',
  'question': 'Would + S + V1?',
  'nominal': 'S + would + be + complement',
  'example': 'He said he would help me.',
  'translation': 'Dia berkata bahwa dia akan membantuku.',
  'signals': ['said', 'told', 'thought', 'promised'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 14,
  'slug': 'past-future-continuous',
  'name': 'Past Future Continuous',
  'group': 'Past Future',
  'use': 'Kegiatan yang akan sedang berlangsung menurut sudut pandang masa lalu.',
  'positive': 'S + would + be + V-ing',
  'negative': 'S + would + not + be + V-ing',
  'question': 'Would + S + be + V-ing?',
  'nominal': 'S + would + be + being + complement (very uncommon)',
  'example': 'She said she would be waiting.',
  'translation': 'Dia berkata bahwa dia akan sedang menunggu.',
  'signals': ['said', 'thought', 'at that time'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 15,
  'slug': 'past-future-perfect',
  'name': 'Past Future Perfect',
  'group': 'Past Future',
  'use': 'Kegiatan yang diperkirakan sudah selesai pada titik tertentu dari sudut pandang '
         'masa lalu.',
  'positive': 'S + would + have + V3',
  'negative': 'S + would + not + have + V3',
  'question': 'Would + S + have + V3?',
  'nominal': 'S + would + have + been + complement',
  'example': 'I thought they would have arrived by noon.',
  'translation': 'Saya pikir mereka akan sudah tiba sebelum tengah hari.',
  'signals': ['thought', 'expected', 'by then'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'},
 {'number': 16,
  'slug': 'past-future-perfect-continuous',
  'name': 'Past Future Perfect Continuous',
  'group': 'Past Future',
  'use': 'Menekankan durasi kegiatan sampai titik tertentu dalam sudut pandang masa lalu.',
  'positive': 'S + would + have + been + V-ing',
  'negative': 'S + would + not + have + been + V-ing',
  'question': 'Would + S + have + been + V-ing?',
  'nominal': 'Bentuk nominal tidak lazim; fokus pada durasi kegiatan.',
  'example': 'He said he would have been studying for three hours.',
  'translation': 'Dia berkata bahwa dia akan sudah belajar selama tiga jam.',
  'signals': ['for', 'by then', 'said', 'thought'],
  'notes': ['Tentukan konteks waktunya sebelum memilih bentuk kata kerja.',
            'Periksa auxiliary dan bentuk main verb agar keduanya sesuai dengan tense.',
            'Signal words membantu, tetapi makna dan konteks kalimat tetap menjadi '
            'petunjuk utama.'],
  'mistake': 'Jangan mencampur auxiliary dari tense berbeda. Cocokkan bentuk auxiliary dan '
             'main verb dengan pola tense.'}]


# ---------------------------------------------------------------------
# 8. IRREGULAR VERBS DICTIONARY: 200 ENTRIES
# ---------------------------------------------------------------------
# A slash indicates accepted spelling variants. Some verbs have regional
# variations between British and American English.

IRREGULAR_VERBS: list[dict[str, str]] = [
    {"v1": v1, "v2": v2, "v3": v3, "meaning": meaning}
    for v1, v2, v3, meaning in [('arise', 'arose', 'arisen', 'muncul / timbul'),
 ('awake', 'awoke', 'awoken', 'terbangun'),
 ('be', 'was/were', 'been', 'ada / menjadi'),
 ('bear', 'bore', 'borne', 'menanggung / melahirkan'),
 ('beat', 'beat', 'beaten', 'memukul / mengalahkan'),
 ('become', 'became', 'become', 'menjadi'),
 ('begin', 'began', 'begun', 'memulai'),
 ('bend', 'bent', 'bent', 'membengkokkan'),
 ('bet', 'bet', 'bet', 'bertaruh'),
 ('bind', 'bound', 'bound', 'mengikat'),
 ('bite', 'bit', 'bitten', 'menggigit'),
 ('bleed', 'bled', 'bled', 'berdarah'),
 ('blow', 'blew', 'blown', 'meniup'),
 ('break', 'broke', 'broken', 'memecahkan'),
 ('breed', 'bred', 'bred', 'mengembangbiakkan'),
 ('bring', 'brought', 'brought', 'membawa'),
 ('broadcast', 'broadcast', 'broadcast', 'menyiarkan'),
 ('build', 'built', 'built', 'membangun'),
 ('burn', 'burnt/burned', 'burnt/burned', 'membakar'),
 ('burst', 'burst', 'burst', 'meledak'),
 ('buy', 'bought', 'bought', 'membeli'),
 ('cast', 'cast', 'cast', 'melemparkan'),
 ('catch', 'caught', 'caught', 'menangkap'),
 ('choose', 'chose', 'chosen', 'memilih'),
 ('cling', 'clung', 'clung', 'melekat'),
 ('come', 'came', 'come', 'datang'),
 ('cost', 'cost', 'cost', 'berharga'),
 ('creep', 'crept', 'crept', 'merayap'),
 ('cut', 'cut', 'cut', 'memotong'),
 ('deal', 'dealt', 'dealt', 'berurusan'),
 ('dig', 'dug', 'dug', 'menggali'),
 ('do', 'did', 'done', 'melakukan'),
 ('draw', 'drew', 'drawn', 'menggambar / menarik'),
 ('dream', 'dreamt/dreamed', 'dreamt/dreamed', 'bermimpi'),
 ('drink', 'drank', 'drunk', 'minum'),
 ('drive', 'drove', 'driven', 'mengemudi'),
 ('eat', 'ate', 'eaten', 'makan'),
 ('fall', 'fell', 'fallen', 'jatuh'),
 ('feed', 'fed', 'fed', 'memberi makan'),
 ('feel', 'felt', 'felt', 'merasa'),
 ('fight', 'fought', 'fought', 'bertarung'),
 ('find', 'found', 'found', 'menemukan'),
 ('fit', 'fit/fitted', 'fit/fitted', 'pas / menyesuaikan'),
 ('flee', 'fled', 'fled', 'melarikan diri'),
 ('fling', 'flung', 'flung', 'melemparkan'),
 ('fly', 'flew', 'flown', 'terbang'),
 ('forbid', 'forbade', 'forbidden', 'melarang'),
 ('forget', 'forgot', 'forgotten', 'melupakan'),
 ('forgive', 'forgave', 'forgiven', 'memaafkan'),
 ('freeze', 'froze', 'frozen', 'membeku'),
 ('get', 'got', 'got/gotten', 'mendapatkan'),
 ('give', 'gave', 'given', 'memberi'),
 ('go', 'went', 'gone', 'pergi'),
 ('grind', 'ground', 'ground', 'menggiling'),
 ('grow', 'grew', 'grown', 'tumbuh'),
 ('hang', 'hung', 'hung', 'menggantung'),
 ('have', 'had', 'had', 'memiliki'),
 ('hear', 'heard', 'heard', 'mendengar'),
 ('hide', 'hid', 'hidden', 'bersembunyi / menyembunyikan'),
 ('hit', 'hit', 'hit', 'memukul'),
 ('hold', 'held', 'held', 'memegang'),
 ('hurt', 'hurt', 'hurt', 'menyakiti'),
 ('keep', 'kept', 'kept', 'menjaga'),
 ('kneel', 'knelt/kneeled', 'knelt/kneeled', 'berlutut'),
 ('know', 'knew', 'known', 'mengetahui'),
 ('lay', 'laid', 'laid', 'meletakkan'),
 ('lead', 'led', 'led', 'memimpin'),
 ('lean', 'leant/leaned', 'leant/leaned', 'bersandar'),
 ('leap', 'leapt/leaped', 'leapt/leaped', 'melompat'),
 ('learn', 'learnt/learned', 'learnt/learned', 'belajar'),
 ('leave', 'left', 'left', 'meninggalkan'),
 ('lend', 'lent', 'lent', 'meminjamkan'),
 ('let', 'let', 'let', 'membiarkan'),
 ('lie', 'lay', 'lain', 'berbaring'),
 ('light', 'lit/lighted', 'lit/lighted', 'menyalakan'),
 ('lose', 'lost', 'lost', 'kehilangan'),
 ('make', 'made', 'made', 'membuat'),
 ('mean', 'meant', 'meant', 'berarti'),
 ('meet', 'met', 'met', 'bertemu'),
 ('melt', 'melted', 'molten/melted', 'meleleh'),
 ('mislead', 'misled', 'misled', 'menyesatkan'),
 ('mistake', 'mistook', 'mistaken', 'salah mengira'),
 ('overcome', 'overcame', 'overcome', 'mengatasi'),
 ('overtake', 'overtook', 'overtaken', 'menyalip'),
 ('pay', 'paid', 'paid', 'membayar'),
 ('prove', 'proved', 'proven/proved', 'membuktikan'),
 ('put', 'put', 'put', 'meletakkan'),
 ('quit', 'quit', 'quit', 'berhenti'),
 ('read', 'read', 'read', 'membaca'),
 ('ride', 'rode', 'ridden', 'mengendarai'),
 ('ring', 'rang', 'rung', 'berdering'),
 ('rise', 'rose', 'risen', 'naik'),
 ('run', 'ran', 'run', 'berlari'),
 ('say', 'said', 'said', 'mengatakan'),
 ('see', 'saw', 'seen', 'melihat'),
 ('seek', 'sought', 'sought', 'mencari'),
 ('sell', 'sold', 'sold', 'menjual'),
 ('send', 'sent', 'sent', 'mengirim'),
 ('set', 'set', 'set', 'mengatur / meletakkan'),
 ('sew', 'sewed', 'sewn/sewed', 'menjahit'),
 ('shake', 'shook', 'shaken', 'mengguncang'),
 ('shine', 'shone', 'shone', 'bersinar'),
 ('shoot', 'shot', 'shot', 'menembak'),
 ('show', 'showed', 'shown/showed', 'menunjukkan'),
 ('shrink', 'shrank', 'shrunk', 'menyusut'),
 ('shut', 'shut', 'shut', 'menutup'),
 ('sing', 'sang', 'sung', 'bernyanyi'),
 ('sink', 'sank', 'sunk', 'tenggelam'),
 ('sit', 'sat', 'sat', 'duduk'),
 ('sleep', 'slept', 'slept', 'tidur'),
 ('slide', 'slid', 'slid', 'meluncur'),
 ('sling', 'slung', 'slung', 'melempar'),
 ('speak', 'spoke', 'spoken', 'berbicara'),
 ('speed', 'sped/speeded', 'sped/speeded', 'melaju'),
 ('spell', 'spelt/spelled', 'spelt/spelled', 'mengeja'),
 ('spend', 'spent', 'spent', 'menghabiskan'),
 ('spill', 'spilt/spilled', 'spilt/spilled', 'menumpahkan'),
 ('spin', 'spun', 'spun', 'berputar'),
 ('spit', 'spat/spit', 'spat/spit', 'meludah'),
 ('split', 'split', 'split', 'membelah'),
 ('spoil', 'spoilt/spoiled', 'spoilt/spoiled', 'merusak'),
 ('spread', 'spread', 'spread', 'menyebarkan'),
 ('spring', 'sprang', 'sprung', 'melompat / muncul'),
 ('stand', 'stood', 'stood', 'berdiri'),
 ('steal', 'stole', 'stolen', 'mencuri'),
 ('stick', 'stuck', 'stuck', 'menempel'),
 ('sting', 'stung', 'stung', 'menyengat'),
 ('stink', 'stank/stunk', 'stunk', 'berbau busuk'),
 ('strike', 'struck', 'struck/stricken', 'memukul / menyerang'),
 ('swear', 'swore', 'sworn', 'bersumpah'),
 ('sweep', 'swept', 'swept', 'menyapu'),
 ('swim', 'swam', 'swum', 'berenang'),
 ('swing', 'swung', 'swung', 'berayun'),
 ('take', 'took', 'taken', 'mengambil'),
 ('teach', 'taught', 'taught', 'mengajar'),
 ('tear', 'tore', 'torn', 'merobek'),
 ('tell', 'told', 'told', 'memberi tahu'),
 ('think', 'thought', 'thought', 'berpikir'),
 ('throw', 'threw', 'thrown', 'melempar'),
 ('understand', 'understood', 'understood', 'memahami'),
 ('undertake', 'undertook', 'undertaken', 'melaksanakan'),
 ('upset', 'upset', 'upset', 'membuat kesal'),
 ('wake', 'woke', 'woken', 'bangun'),
 ('wear', 'wore', 'worn', 'memakai'),
 ('weave', 'wove', 'woven', 'menenun'),
 ('weep', 'wept', 'wept', 'menangis'),
 ('win', 'won', 'won', 'menang'),
 ('wind', 'wound', 'wound', 'memutar'),
 ('withdraw', 'withdrew', 'withdrawn', 'menarik / mengundurkan'),
 ('withstand', 'withstood', 'withstood', 'menahan'),
 ('wring', 'wrung', 'wrung', 'memeras'),
 ('write', 'wrote', 'written', 'menulis'),
 ('abide', 'abode/abided', 'abode/abided', 'mematuhi / tinggal'),
 ('alight', 'alit/alighted', 'alit/alighted', 'turun'),
 ('backslide', 'backslid', 'backslidden/backslid', 'kembali ke kebiasaan lama'),
 ('befall', 'befell', 'befallen', 'menimpa'),
 ('behold', 'beheld', 'beheld', 'melihat'),
 ('beset', 'beset', 'beset', 'mengepung / mengganggu'),
 ('bid', 'bid', 'bid', 'menawar'),
 ('browbeat', 'browbeat', 'browbeaten', 'mengintimidasi'),
 ('chide', 'chid/chided', 'chidden/chided', 'memarahi'),
 ('cleave', 'clove/cleft', 'cloven/cleft', 'membelah'),
 ('dwell', 'dwelt/dwelled', 'dwelt/dwelled', 'tinggal'),
 ('forsake', 'forsook', 'forsaken', 'meninggalkan'),
 ('gild', 'gilt/gilded', 'gilt/gilded', 'melapisi emas'),
 ('hew', 'hewed', 'hewn/hewed', 'menebang / memahat'),
 ('inlay', 'inlaid', 'inlaid', 'melapisi / menghias'),
 ('interweave', 'interwove', 'interwoven', 'menjalin'),
 ('overdraw', 'overdrew', 'overdrawn', 'menarik melebihi saldo'),
 ('overhear', 'overheard', 'overheard', 'tidak sengaja mendengar'),
 ('overrun', 'overran', 'overrun', 'menyerbu / melampaui'),
 ('rewrite', 'rewrote', 'rewritten', 'menulis ulang'),
 ('saw', 'sawed', 'sawn/sawed', 'menggergaji'),
 ('slay', 'slew', 'slain', 'membunuh'),
 ('slink', 'slunk', 'slunk', 'menyelinap'),
 ('smite', 'smote', 'smitten', 'memukul keras'),
 ('sow', 'sowed', 'sown/sowed', 'menabur'),
 ('strew', 'strewed', 'strewn/strewed', 'menaburkan'),
 ('strive', 'strove', 'striven', 'berusaha keras'),
 ('thrust', 'thrust', 'thrust', 'mendorong'),
 ('tread', 'trod', 'trodden', 'menginjak'),
 ('undergo', 'underwent', 'undergone', 'menjalani'),
 ('undo', 'undid', 'undone', 'membatalkan'),
 ('unfreeze', 'unfroze', 'unfrozen', 'mencairkan kembali'),
 ('uphold', 'upheld', 'upheld', 'menegakkan'),
 ('wean', 'weaned', 'weaned', 'menyapih'),
 ('beget', 'begot', 'begotten', 'menghasilkan / memperanakkan'),
 ('bereave', 'bereft/bereaved', 'bereft/bereaved', 'kehilangan orang tercinta'),
 ('beseech', 'besought/beseeched', 'besought/beseeched', 'memohon'),
 ('rebind', 'rebound', 'rebound', 'mengikat kembali'),
 ('crow', 'crew/crowed', 'crowed', 'berkokok'),
 ('gainsay', 'gainsaid', 'gainsaid', 'menyangkal'),
 ('handwrite', 'handwrote', 'handwritten', 'menulis tangan'),
 ('inbreed', 'inbred', 'inbred', 'mengembangbiakkan dalam satu garis'),
 ('overbid', 'overbid', 'overbid', 'menawar terlalu tinggi'),
 ('overcast', 'overcast', 'overcast', 'menyelimuti / mendung'),
 ('oversleep', 'overslept', 'overslept', 'bangun kesiangan'),
 ('presell', 'presold', 'presold', 'menjual sebelum tersedia'),
 ('typeset', 'typeset', 'typeset', 'menata huruf cetak'),
 ('waylay', 'waylaid', 'waylaid', 'mencegat')]
]


# Frequently used verbs are highlighted first and include practical examples.
# The full dictionary remains available below the highlighted entries.
COMMON_VERB_EXAMPLES: dict[str, tuple[str, str]] = {
    "be": ("I am happy today.", "Saya bahagia hari ini."),
    "become": ("She became a teacher.", "Dia menjadi seorang guru."),
    "begin": ("The class began at eight.", "Kelas dimulai pukul delapan."),
    "break": ("Be careful not to break the glass.", "Hati-hati agar tidak memecahkan gelas."),
    "bring": ("Please bring your notebook tomorrow.", "Tolong bawa buku catatanmu besok."),
    "build": ("They built a small house.", "Mereka membangun sebuah rumah kecil."),
    "buy": ("I bought a new dictionary.", "Saya membeli kamus baru."),
    "catch": ("He caught the bus this morning.", "Dia berhasil mengejar bus pagi ini."),
    "choose": ("You can choose your favorite topic.", "Kamu bisa memilih topik favoritmu."),
    "come": ("My friends came early.", "Teman-temanku datang lebih awal."),
    "do": ("I have done my homework.", "Saya sudah mengerjakan PR saya."),
    "drink": ("She drank a glass of water.", "Dia minum segelas air."),
    "drive": ("My father drove us to school.", "Ayah mengantar kami ke sekolah dengan mobil."),
    "eat": ("We ate dinner together.", "Kami makan malam bersama."),
    "fall": ("The leaves fell from the tree.", "Daun-daun jatuh dari pohon."),
    "feel": ("I felt better after resting.", "Saya merasa lebih baik setelah beristirahat."),
    "find": ("She found her missing pencil.", "Dia menemukan pensilnya yang hilang."),
    "forget": ("Do not forget your assignment.", "Jangan lupa tugasmu."),
    "get": ("He got a good score.", "Dia mendapat nilai yang bagus."),
    "give": ("The teacher gave us a quiz.", "Guru memberi kami sebuah kuis."),
    "go": ("They went to the library.", "Mereka pergi ke perpustakaan."),
    "have": ("We had a great lesson.", "Kami mendapatkan pelajaran yang menyenangkan."),
    "hear": ("I heard a strange sound.", "Saya mendengar suara aneh."),
    "keep": ("Keep your notes in a folder.", "Simpan catatanmu di dalam folder."),
    "know": ("I knew the answer.", "Saya tahu jawabannya."),
    "leave": ("She left her book at home.", "Dia meninggalkan bukunya di rumah."),
    "make": ("They made a birthday card.", "Mereka membuat kartu ulang tahun."),
    "meet": ("I met my new classmates.", "Saya bertemu teman-teman sekelas yang baru."),
    "pay": ("He paid for the tickets.", "Dia membayar tiket-tiket itu."),
    "read": ("I read an interesting story.", "Saya membaca cerita yang menarik."),
    "run": ("She ran in the school competition.", "Dia berlari dalam perlombaan sekolah."),
    "say": ("He said thank you.", "Dia mengucapkan terima kasih."),
    "see": ("We saw a rainbow yesterday.", "Kami melihat pelangi kemarin."),
    "send": ("I sent the file to my teacher.", "Saya mengirim file itu kepada guru saya."),
    "sing": ("They sang together at the event.", "Mereka bernyanyi bersama di acara itu."),
    "sit": ("We sat near the window.", "Kami duduk dekat jendela."),
    "sleep": ("The baby slept peacefully.", "Bayi itu tidur dengan nyenyak."),
    "speak": ("She spoke English confidently.", "Dia berbicara bahasa Inggris dengan percaya diri."),
    "spend": ("I spent two hours studying.", "Saya menghabiskan dua jam untuk belajar."),
    "take": ("Please take your umbrella.", "Tolong bawa payungmu."),
    "teach": ("Our teacher taught us new words.", "Guru kami mengajari kami kata-kata baru."),
    "tell": ("He told me the good news.", "Dia memberitahuku kabar baik."),
    "think": ("I thought about the question.", "Saya memikirkan pertanyaan itu."),
    "understand": ("Now I understand the lesson.", "Sekarang saya memahami pelajaran itu."),
    "wear": ("She wore a blue jacket.", "Dia mengenakan jaket biru."),
    "win": ("Our team won the match.", "Tim kami memenangkan pertandingan."),
    "write": ("I wrote a short paragraph.", "Saya menulis sebuah paragraf pendek."),
}

for _verb in IRREGULAR_VERBS:
    _example = COMMON_VERB_EXAMPLES.get(_verb["v1"])
    _verb["example"] = _example[0] if _example else "—"
    _verb["translation"] = _example[1] if _example else ""
    _verb["common"] = "yes" if _example else "no"


# ---------------------------------------------------------------------
# 9. TENSE LESSON ROUTES
# ---------------------------------------------------------------------

@app.route("/tenses")
def tenses_index():
    template = """
    <div class="breadcrumb"><a href="{{ url_for('home') }}">Home</a> / 16 English Tenses</div>
    <section class="lesson-head">
        <span class="eyebrow">Complete tense guide · 16 lessons</span>
        <h1>16 English Tenses</h1>
        <p>Pelajari fungsi, rumus verbal dan nominal, contoh, serta signal words dalam satu tempat.</p>
    </section>
    <div class="section-head">
        <div><h2>Choose a tense</h2><p>Mulai dari Simple Present, lalu lanjutkan sesuai urutan.</p></div>
    </div>
    <section class="grid">
        {% for tense in tenses %}
        <article class="card topic-card">
            <div class="topic-top">
                <span class="number">{{ "%02d"|format(tense.number) }}</span>
                <span class="level">{{ tense.group }}</span>
            </div>
            <h3>{{ tense.name }}</h3>
            <p>{{ tense.use }}</p>
            <a class="btn btn-light" href="{{ url_for('tense_detail', slug=tense.slug) }}">Study this tense →</a>
        </article>
        {% endfor %}
    </section>
    """
    return page(template, "16 English Tenses", tenses=TENSES)


@app.route("/tenses/<slug>")
def tense_detail(slug: str):
    tense = next((item for item in TENSES if item["slug"] == slug), None)
    if tense is None:
        abort(404)

    previous_item = TENSES[tense["number"] - 2] if tense["number"] > 1 else None
    next_item = TENSES[tense["number"]] if tense["number"] < len(TENSES) else None

    template = """
    <div class="breadcrumb"><a href="{{ url_for('tenses_index') }}">16 English Tenses</a> / {{ tense.name }}</div>
    <section class="lesson-head">
        <span class="eyebrow">Tense {{ tense.number }} of 16 · {{ tense.group }}</span>
        <h1>{{ tense.name }}</h1>
        <p>{{ tense.use }}</p>
    </section>
    <div class="lesson-layout">
        <div>
            <section class="card lesson-section">
                <h2>When do we use it?</h2>
                <p>{{ tense.use }}</p>
                <h3>Signal words</h3>
                <p>{% for word in tense.signals %}<span class="signal-chip">{{ word }}</span>{% endfor %}</p>
            </section>
            <section class="card lesson-section">
                <h2>Verbal sentence patterns</h2>
                <div class="formula">Positive: {{ tense.positive }}</div>
                <div class="formula">Negative: {{ tense.negative }}</div>
                <div class="formula">Interrogative: {{ tense.question }}</div>
            </section>
            <section class="card lesson-section">
                <h2>Nominal sentence pattern</h2>
                <div class="formula">{{ tense.nominal }}</div>
                <p class="muted">Beberapa bentuk continuous dan perfect continuous umumnya berfokus pada verb, sehingga pola nominalnya tidak lazim digunakan.</p>
            </section>
            <section class="card lesson-section">
                <h2>Example</h2>
                <div class="example"><strong>{{ tense.example }}</strong>{{ tense.translation }}</div>
            </section>
            <section class="card lesson-section">
                <h2>Important notes</h2>
                {% for note in tense.notes %}<div class="example">{{ note }}</div>{% endfor %}
                <div class="mistake"><strong>Common reminder</strong><p>{{ tense.mistake }}</p></div>
            </section>
            <a class="btn" href="{{ url_for('grammar_index') }}">Review basic grammar</a>
            <div style="display:flex;justify-content:space-between;gap:10px;margin-top:20px;flex-wrap:wrap">
                {% if previous_item %}<a class="btn btn-light" href="{{ url_for('tense_detail', slug=previous_item.slug) }}">← Previous</a>{% else %}<span></span>{% endif %}
                {% if next_item %}<a class="btn" href="{{ url_for('tense_detail', slug=next_item.slug) }}">Next tense →</a>{% else %}<a class="btn" href="{{ url_for('tenses_index') }}">All tenses</a>{% endif %}
            </div>
        </div>
        <aside class="card sidebar">
            <h3>All 16 tenses</h3>
            {% for item in all_tenses %}
            <a href="{{ url_for('tense_detail', slug=item.slug) }}">{{ "%02d"|format(item.number) }} · {{ item.name }}</a>
            {% endfor %}
        </aside>
    </div>
    """
    return page(
        template,
        tense["name"],
        tense=tense,
        all_tenses=TENSES,
        previous_item=previous_item,
        next_item=next_item,
    )


# ---------------------------------------------------------------------
# 10. IRREGULAR VERBS DICTIONARY ROUTE
# ---------------------------------------------------------------------

@app.route("/verbs")
def verbs_index():
    search_term = request.args.get("q", "").strip().lower()
    filtered_verbs = [
        item for item in IRREGULAR_VERBS
        if not search_term
        or search_term in item["v1"].lower()
        or search_term in item["v2"].lower()
        or search_term in item["v3"].lower()
        or search_term in item["meaning"].lower()
        or search_term in item.get("example", "").lower()
    ]
    filtered_verbs.sort(key=lambda item: (item.get("common") != "yes", item["v1"]))

    template = """
    <div class="breadcrumb"><a href="{{ url_for('home') }}">Home</a> / Irregular Verbs</div>
    <section class="lesson-head">
        <span class="eyebrow">Vocabulary library · {{ total_verbs }} verbs</span>
        <h1>Irregular Verbs Dictionary</h1>
        <p>Verbs yang sering digunakan ditampilkan lebih dahulu, lengkap dengan contoh kalimat dan artinya. Cari berdasarkan V1, V2, V3, atau makna.</p>
    </section>
    <section class="card">
        <form method="GET" action="{{ url_for('verbs_index') }}">
            <label for="q"><strong>Search a verb or meaning</strong></label>
            <div class="search-row">
                <input id="q" name="q" type="text" value="{{ search_term }}" placeholder="Example: write, written, menulis">
                <button class="btn" type="submit">Search</button>
                <a class="btn btn-light" href="{{ url_for('verbs_index') }}">Reset</a>
            </div>
        </form>
        <p class="muted">Showing {{ verbs|length }} of {{ total_verbs }} entries. Common verbs are listed first.</p>
        <div class="table-wrap">
            <table>
                <thead><tr><th>No.</th><th>V1</th><th>V2</th><th>V3</th><th>Meaning</th><th>Example</th></tr></thead>
                <tbody>
                {% for verb in verbs %}
                <tr>
                    <td>{{ loop.index }}</td>
                    <td><strong>{{ verb.v1 }}</strong></td>
                    <td>{{ verb.v2 }}</td>
                    <td>{{ verb.v3 }}</td>
                    <td>{{ verb.meaning }}</td>
                    <td>{% if verb.example != "—" %}<strong>{{ verb.example }}</strong><br><small class="muted">{{ verb.translation }}</small>{% else %}<span class="muted">Example not added yet</span>{% endif %}</td>
                </tr>
                {% else %}
                <tr><td colspan="6">No matching verb found. Try another keyword.</td></tr>
                {% endfor %}
                </tbody>
            </table>
        </div>
    </section>
    <section class="card" style="margin-top:18px">
        <h2>How to learn irregular verbs</h2>
        <ol>
            <li>Pelajari 5–10 kata dalam satu sesi.</li>
            <li>Tutup kolom V2 dan V3, lalu coba ingat kembali.</li>
            <li>Buat satu kalimat sederhana menggunakan V1 atau V2.</li>
            <li>Ulangi kata yang masih tertukar pada sesi berikutnya.</li>
        </ol>
        <p class="muted">Catatan: beberapa kata memiliki variasi British dan American English. Variasi umum ditampilkan dengan tanda garis miring.</p>
    </section>
    """
    return page(
        template,
        "Irregular Verbs",
        verbs=filtered_verbs,
        search_term=search_term,
        total_verbs=len(IRREGULAR_VERBS),
    )


# ---------------------------------------------------------------------
# 11. ABOUT TENSIFY: COMPLETE BRAND AND PLATFORM PAGE
# ---------------------------------------------------------------------

@app.route("/about")
def about():
    template = """
    <section class="about-hero">
        <div class="about-copy">
            <span class="eyebrow">Get to know us</span>
            <h1>Learning English, made clearer and friendlier.</h1>
            <p>TENSIFY adalah platform pembelajaran bahasa Inggris yang membantu pelajar memahami grammar secara bertahap melalui materi, contoh, latihan, dan evaluasi.</p>
            <a class="btn" href="{{ url_for('grammar_index') }}">Start learning</a>
        </div>
        <div class="about-logo">
            <div class="logo-card">
                <span class="logo-word">TEN<span>SIFY</span></span>
                <small>LEARNING ENGLISH TOGETHER!</small>
                <span class="logo-stars">✦ ✧</span>
            </div>
        </div>
    </section>

    <section class="about-section">
        <div class="about-heading">
            <span class="eyebrow">Our story</span>
            <h2>Why TENSIFY was created</h2>
        </div>
        <p>TENSIFY dibuat dengan gagasan sederhana: belajar bahasa Inggris seharusnya terasa terarah, mudah diikuti, dan tidak membuat pelajar harus berpindah-pindah sumber untuk memahami satu konsep dasar. Materi disusun dari fondasi grammar, dilanjutkan ke tenses, kosakata, dan latihan.</p>
    </section>

    <section class="about-grid">
        <article class="about-feature feature-pink">
            <span class="feature-icon">♡</span>
            <h3>Our mission</h3>
            <p>Menyediakan pengalaman belajar grammar yang jelas, terstruktur, dan ramah bagi pelajar.</p>
        </article>
        <article class="about-feature feature-teal">
            <span class="feature-icon">✦</span>
            <h3>Our vision</h3>
            <p>Membantu lebih banyak pelajar membangun kepercayaan diri dalam memahami dan menggunakan bahasa Inggris.</p>
        </article>
    </section>

    <section class="about-section">
        <div class="about-heading">
            <span class="eyebrow">Explore the platform</span>
            <h2>What you can learn</h2>
            <p>Materi TENSIFY dirancang untuk saling terhubung.</p>
        </div>
        <div class="about-grid four">
            <article class="about-feature">
                <span class="feature-icon">01</span>
                <h3>Grammar Notes</h3>
                <p>Fondasi grammar dari Parts of Speech hingga Elliptical Sentences.</p>
                <a href="{{ url_for('grammar_index') }}">Explore grammar →</a>
            </article>
            <article class="about-feature">
                <span class="feature-icon">02</span>
                <h3>16 English Tenses</h3>
                <p>Fungsi, pola kalimat, contoh, dan signal words untuk 16 tenses.</p>
                <a href="{{ url_for('tenses_index') }}">Explore tenses →</a>
            </article>
            <article class="about-feature">
                <span class="feature-icon">03</span>
                <h3>Irregular Verbs</h3>
                <p>Kamus 200 kata kerja tidak beraturan beserta V1, V2, V3, dan artinya.</p>
                <a href="{{ url_for('verbs_index') }}">Open dictionary →</a>
            </article>
            <article class="about-feature">
                <span class="feature-icon">04</span>
                <h3>Practice & Review</h3>
                <p>Latihan, nilai, pembahasan, dan arahan materi untuk dipelajari kembali.</p>
                <a href="{{ url_for('practice_hub') }}">Start practice →</a>
            </article>
        </div>
    </section>

    <section class="about-section learning-path">
        <span class="eyebrow">Your learning journey</span>
        <h2>Learn step by step</h2>
        <div class="journey">
            <div><b>01</b><strong>Build the basics</strong><span>Understand words and sentence structure.</span></div>
            <div><b>02</b><strong>Explore tenses</strong><span>Learn how time and verb forms work.</span></div>
            <div><b>03</b><strong>Grow vocabulary</strong><span>Practice irregular verbs and useful words.</span></div>
            <div><b>04</b><strong>Practice & improve</strong><span>Review feedback and strengthen weak topics.</span></div>
        </div>
    </section>

    <section class="about-cta">
        <h2>Small steps make progress.</h2>
        <p>Choose a lesson, practice what you learn, and keep moving forward.</p>
        <a class="btn btn-light" href="{{ url_for('practice_hub') }}">Explore TENSIFY Practice</a>
    </section>
    """
    return page(template, "About TENSIFY")


# ---------------------------------------------------------------------
# 12. PRACTICE HUB AND ADDITIONAL QUIZ MODES
# ---------------------------------------------------------------------

# Questions are generated deterministically so the exact same quiz is graded
# after submission. The existing Grammar Notes quizzes remain available.

def build_practice_questions(mode: str) -> list[dict[str, Any]]:
    if mode not in {"tenses", "verbs", "mixed"}:
        abort(404)

    tense_questions = []
    if mode in {"tenses", "mixed"}:
        tense_items = TENSES if mode == "tenses" else TENSES[:8]
        for index, tense in enumerate(tense_items):
            # Four consecutive options; rotate the correct option's position.
            option_items = [TENSES[(index + offset) % len(TENSES)] for offset in range(4)]
            shift = index % 4
            option_items = option_items[shift:] + option_items[:shift]
            choices = [item["name"] for item in option_items]
            answer = next(i for i, item in enumerate(option_items) if item["slug"] == tense["slug"])
            tense_questions.append({
                "id": index + 1,
                "question": f"Which tense is commonly used for this purpose: {tense['use']}",
                "choices": choices,
                "answer": answer,
                "explanation": f"{tense['name']} digunakan untuk: {tense['use']} Pola positifnya: {tense['positive']}.",
                "wrong_explanation": "Perhatikan konteks waktu dan tujuan kalimat. Setiap tense memiliki fungsi yang berbeda.",
                "lesson_title": tense["name"],
                "lesson_url": url_for("tense_detail", slug=tense["slug"]),
            })
        if mode == "tenses":
            return tense_questions

    common = [item for item in IRREGULAR_VERBS if item.get("common") == "yes"]
    preferred_order = [
        "bring", "buy", "think", "teach", "catch", "write", "speak", "take",
        "go", "do", "eat", "see", "make", "get", "give", "come", "begin",
        "break", "choose", "drink", "drive", "find", "feel", "know", "leave",
        "say", "send", "read", "run", "have", "be", "become", "build", "fall",
        "forget", "hear", "keep", "meet", "pay", "sing", "sit", "sleep", "spend",
        "tell", "understand", "wear", "win",
    ]
    common_by_v1 = {item["v1"]: item for item in common}
    common = [common_by_v1[word] for word in preferred_order if word in common_by_v1]
    common += [item for item in IRREGULAR_VERBS if item.get("common") == "yes" and item["v1"] not in preferred_order]

    if mode == "verbs":
        selected_verbs = common[:20]
    else:  # Mixed quiz combines eight tense questions and eight verb questions.
        selected_verbs = common[20:28]

    all_forms = []
    for item in common:
        for form in (item["v2"], item["v3"]):
            if "/" not in form and form not in all_forms:
                all_forms.append(form)

    questions = []
    for index, verb in enumerate(selected_verbs):
        ask_v2 = index % 2 == 0
        correct = verb["v2"] if ask_v2 else verb["v3"]
        distractors = [form for form in all_forms if form != correct]
        # Deterministic distractors, rotated to avoid an always-first answer.
        start = (index * 3) % len(distractors)
        options = [correct] + [distractors[(start + offset) % len(distractors)] for offset in range(3)]
        shift = index % 4
        options = options[shift:] + options[:shift]
        answer = options.index(correct)
        questions.append({
            "id": index + 1 + (8 if mode == "mixed" else 0),
            "question": f"Choose the {('V2' if ask_v2 else 'V3')} form of '{verb['v1']}'.",
            "choices": options,
            "answer": answer,
            "explanation": f"{verb['v1']} – {verb['v2']} – {verb['v3']} means '{verb['meaning']}'. Example: {verb['example']} ({verb['translation']})",
            "wrong_explanation": "Bentuk V2 digunakan untuk Simple Past, sedangkan V3 digunakan bersama auxiliary pada perfect tense dan passive voice.",
            "lesson_title": f"{verb['v1']} – {verb['v2']} – {verb['v3']}",
            "lesson_url": url_for("verbs_index", q=verb["v1"]),
        })
    return tense_questions + questions if mode == "mixed" else questions


@app.route("/practice")
def practice_hub():
    template = """
    <div class="breadcrumb"><a href="{{ url_for('home') }}">Home</a> / Practice</div>
    <section class="lesson-head">
        <span class="eyebrow">Practice and review</span>
        <h1>Practice Hub</h1>
        <p>Pilih latihan sesuai materi. Setiap sesi memberikan nilai, pembahasan, dan tautan untuk mengulang pelajaran.</p>
    </section>
    <section class="grid">
        <article class="card topic-card">
            <span class="eyebrow">11 topics</span><h3>Grammar Notes Quiz</h3>
            <p>Latihan dasar grammar. Pilih topik dari halaman Grammar Notes untuk mengerjakan kuisnya.</p>
            <a class="btn btn-light" href="{{ url_for('grammar_index') }}">Choose grammar topic →</a>
        </article>
        <article class="card topic-card">
            <span class="eyebrow">16 questions</span><h3>16 Tenses Practice</h3>
            <p>Kenali fungsi dan penggunaan keenam belas English tenses.</p>
            <a class="btn" href="{{ url_for('practice_quiz', mode='tenses') }}">Start tenses quiz →</a>
        </article>
        <article class="card topic-card">
            <span class="eyebrow">20 questions</span><h3>Irregular Verbs Practice</h3>
            <p>Latih perubahan V1, V2, dan V3 dari kata kerja yang sering digunakan.</p>
            <a class="btn" href="{{ url_for('practice_quiz', mode='verbs') }}">Start verbs quiz →</a>
        </article>
        <article class="card topic-card">
            <span class="eyebrow">16 questions</span><h3>Mixed Practice</h3>
            <p>Delapan soal tenses dan delapan soal irregular verbs dalam satu sesi.</p>
            <a class="btn btn-light" href="{{ url_for('practice_quiz', mode='mixed') }}">Start mixed quiz →</a>
        </article>
    </section>
    """
    return page(template, "Practice Hub")


@app.route("/practice/<mode>", methods=["GET", "POST"])
def practice_quiz(mode: str):
    if mode not in {"tenses", "verbs", "mixed"}:
        abort(404)
    questions = build_practice_questions(mode)
    title_map = {"tenses": "16 Tenses Practice", "verbs": "Irregular Verbs Practice", "mixed": "Mixed Practice"}
    title = title_map[mode]

    if request.method == "POST":
        student_name = request.form.get("student_name", "").strip()[:50] or "Guest"
        review = []
        score = 0
        for question in questions:
            raw = request.form.get(f"question_{question['id']}")
            try:
                selected = int(raw) if raw is not None else None
            except ValueError:
                selected = None
            is_correct = selected == question["answer"]
            if is_correct:
                score += 1
            review.append({
                "question": question,
                "selected": selected,
                "is_correct": is_correct,
                "selected_text": question["choices"][selected] if selected is not None and 0 <= selected < len(question["choices"]) else "Not answered",
                "correct_text": question["choices"][question["answer"]],
            })

        with get_db() as connection:
            connection.execute(
                "INSERT INTO quiz_attempts (student_name, topic_slug, score, total, created_at, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                (student_name, f"practice-{mode}", score, len(questions), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), get_device_id()),
            )
            connection.commit()

        percentage = round(score / len(questions) * 100) if questions else 0
        message = ("Excellent work! Pertahankan pemahamanmu." if percentage >= 80 else
                   "Good effort! Baca kembali pembahasan pada jawaban yang belum tepat." if percentage >= 60 else
                   "Tidak apa-apa. Gunakan tautan review untuk belajar lagi, lalu coba ulangi.")
        result_template = """
        <div class="breadcrumb"><a href="{{ url_for('practice_hub') }}">Practice Hub</a> / Result</div>
        <section class="lesson-head">
            <span class="eyebrow">Practice completed</span>
            <h1>{{ title }} · Result</h1>
            <p>{{ student_name }}, berikut hasil latihanmu.</p>
            <div class="score">{{ score }} / {{ total }}</div><strong>{{ percentage }}%</strong>
            <p>{{ message }}</p>
            <a class="btn" href="{{ url_for('practice_quiz', mode=mode) }}">Try again</a>
            <a class="btn btn-light" href="{{ url_for('practice_hub') }}">Back to Practice Hub</a>
        </section>
        <div class="section-head"><div><h2>Answer review</h2><p>Pelajari alasan jawaban benar dan perbaiki bagian yang masih keliru.</p></div></div>
        {% for item in review %}
        <section class="card" style="margin-bottom:14px">
            <div style="display:flex;justify-content:space-between;gap:10px;align-items:center">
                <h3>Question {{ loop.index }}</h3>
                <span class="level">{{ 'Correct' if item.is_correct else 'Needs review' }}</span>
            </div>
            <p><strong>{{ item.question.question }}</strong></p>
            <p class="muted">Your answer: {{ item.selected_text }}</p>
            <p class="correct">Correct answer: {{ item.correct_text }}</p>
            <div class="{{ 'feedback-good' if item.is_correct else 'feedback-bad' }}">
                <strong>Explanation</strong><p>{{ item.question.explanation }}</p>
                {% if not item.is_correct %}<p><strong>Why your answer was incorrect:</strong> {{ item.question.wrong_explanation }}</p>{% endif %}
            </div>
            <a class="btn btn-light" href="{{ item.question.lesson_url }}">Review {{ item.question.lesson_title }} →</a>
        </section>
        {% endfor %}
        """
        return page(result_template, "Practice Result", title=title, student_name=student_name,
                    score=score, total=len(questions), percentage=percentage, message=message,
                    review=review, mode=mode)

    quiz_template = """
    <div class="breadcrumb"><a href="{{ url_for('practice_hub') }}">Practice Hub</a> / {{ title }}</div>
    <section class="lesson-head"><span class="eyebrow">Practice session · {{ questions|length }} questions</span>
        <h1>{{ title }}</h1><p>Jawab pertanyaan berikut. Setelah dikirim, nilai dan pembahasan akan ditampilkan.</p>
    </section>
    <form method="POST" class="card">
        <label for="student_name"><strong>Your name</strong></label>
        <input id="student_name" name="student_name" type="text" maxlength="50" placeholder="Enter your name (optional)">
        {% for q in questions %}
        <div class="question"><h3>{{ loop.index }}. {{ q.question }}</h3>
            {% for choice in q.choices %}
            <label class="choice"><input type="radio" name="question_{{ q.id }}" value="{{ loop.index0 }}" required> {{ choice }}</label>
            {% endfor %}
        </div>
        {% endfor %}
        <button class="btn" type="submit">Submit answers</button>
        <a class="btn btn-light" href="{{ url_for('practice_hub') }}">Cancel</a>
    </form>
    """
    return page(quiz_template, title, title=title, questions=questions)


# ---------------------------------------------------------------------
# 13. EXTENDED NAVIGATION AND RESPONSIVE VISUAL DESIGN
# ---------------------------------------------------------------------

BASE_TEMPLATE = BASE_TEMPLATE.replace(
    """<a href="{{ url_for('home') }}">Home</a>
                <a href="{{ url_for('grammar_index') }}">Grammar</a>
                <a href="{{ url_for('tenses_index') }}">16 Tenses</a>
                <a href="{{ url_for('verbs_index') }}">Verbs</a>
                <a href="{{ url_for('practice_hub') }}">Practice</a>
                <a href="{{ url_for('about') }}">About</a>
                <a href="{{ url_for('progress') }}">Progress</a>""",
    """<a href="{{ url_for('home') }}">Home</a>
                <a href="{{ url_for('grammar_index') }}">Grammar</a>
                <a href="{{ url_for('tenses_index') }}">16 Tenses</a>
                <a href="{{ url_for('verbs_index') }}">Verbs</a>
                <a href="{{ url_for('practice_hub') }}">Practice</a>
                <a href="{{ url_for('about') }}">About</a>
                <a href="{{ url_for('progress') }}">Progress</a>"""
)

BASE_TEMPLATE = BASE_TEMPLATE.replace(
    "        footer { border-top: 1px solid var(--line);",
    """
        .signal-chip {
            display:inline-block; margin:3px 4px 3px 0; padding:5px 10px;
            border-radius:99px; background:var(--pink-light); color:var(--pink-dark);
            font-size:12px; font-weight:900;
        }
        .search-row {
            display:grid; grid-template-columns:1fr auto auto; gap:9px; align-items:center;
        }
        .search-row input { margin:7px 0 14px; }
        .about-hero {
            display:grid; grid-template-columns:1.2fr .8fr; gap:25px; align-items:center;
            padding:48px; border-radius:30px; background:linear-gradient(125deg,#E8F7F3,#FFF0F5);
        }
        .about-copy h1 { max-width:650px; }
        .about-copy p { color:#657B77; max-width:620px; font-size:17px; }
        .about-logo { display:grid; place-items:center; min-height:230px; }
        .logo-card {
            position:relative; background:white; padding:30px 25px 24px; border-radius:28px;
            border:5px solid var(--teal); box-shadow:var(--shadow); text-align:center;
            transform:rotate(3deg);
        }
        .logo-word {
            display:block; font:700 clamp(36px,5vw,58px) 'Fredoka',sans-serif;
            color:white; -webkit-text-stroke:2px var(--teal-dark);
            text-shadow:3px 4px 0 var(--teal);
        }
        .logo-word span { color:var(--pink-dark); -webkit-text-stroke:2px var(--teal-dark); }
        .logo-card small {
            display:block; margin-top:8px; font-weight:900; color:var(--teal-dark);
            letter-spacing:1px;
        }
        .logo-stars { position:absolute; right:13px; top:8px; color:var(--pink-dark); font-size:20px; }
        .about-section { margin:52px 0; }
        .about-section > p { max-width:850px; color:#637875; font-size:17px; }
        .about-heading { margin-bottom:20px; }
        .about-heading p { color:var(--muted); }
        .about-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:18px; }
        .about-grid.four { grid-template-columns:repeat(4,1fr); }
        .about-feature {
            background:white; border:1px solid var(--line); border-radius:22px; padding:24px;
            box-shadow:0 6px 20px rgba(61,85,82,.04);
        }
        .about-feature p { color:var(--muted); font-size:14px; }
        .about-feature a { color:var(--teal-dark); font-weight:900; font-size:13px; }
        .feature-pink { background:var(--pink-light); border-color:#F7DCE6; }
        .feature-teal { background:var(--teal-light); border-color:#D8EFEB; }
        .feature-icon {
            display:inline-grid; place-items:center; width:42px; height:42px;
            border-radius:14px; background:white; color:var(--pink-dark);
            font:700 19px 'Fredoka',sans-serif; margin-bottom:15px;
        }
        .journey { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-top:22px; }
        .journey div {
            display:flex; flex-direction:column; gap:7px; background:white;
            border:1px solid var(--line); border-radius:17px; padding:18px;
        }
        .journey b { color:var(--pink-dark); font:700 25px 'Fredoka',sans-serif; }
        .journey strong { font-family:'Fredoka',sans-serif; }
        .journey span { color:var(--muted); font-size:13px; }
        .about-cta {
            text-align:center; padding:38px 20px; border-radius:25px;
            background:var(--teal-dark); color:white;
        }
        .about-cta p { color:#D8EEEA; }
        .about-cta h2 { color:white; }
        .about-cta .btn-light { border:0; }
        @media (max-width: 900px) {
            .about-grid.four { grid-template-columns:repeat(2,1fr); }
            .journey { grid-template-columns:repeat(2,1fr); }
        }
        @media (max-width: 560px) {
            .about-hero { grid-template-columns:1fr; padding:25px; }
            .about-grid, .about-grid.four, .journey { grid-template-columns:1fr; }
            .search-row { grid-template-columns:1fr; }
        }
        footer { border-top: 1px solid var(--line);"""
)



# ---------------------------------------------------------------------
# 6. START APPLICATION
# ---------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    print("=" * 58)
    print("TENSIFY is running!")
    print("Open this address in your browser: http://127.0.0.1:5000")
    print("Press CTRL+C to stop the server.")
    print("=" * 58)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")

