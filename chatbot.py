"""
AdaptiveChatbot — core logic using Cerebras Llama-3
Adapts exercise difficulty based on student performance.
"""

import random
import re
from typing import Optional, List, Dict
import os
from openai import OpenAI

LEVELS = ["beginner", "intermediate", "advanced"]

DEMO_EXERCISES = {
    "Mathématiques": {
        "beginner": [
            ("Calcule : $3 \\times 7 + 5$", "26"),
            ("Résous : $x + 8 = 15$", "7"),
            ("Calcule : $\\frac{24}{6}$", "4"),
        ],
        "intermediate": [
            ("Résous : $2x^2 - 8 = 0$", "2"),
            ("Calcule la dérivée de $f(x) = 3x^2 + 2x$", "6x + 2"),
            ("Résous : $\\log_2(x) = 3$", "8"),
        ],
        "advanced": [
            ("Calcule $\\int_0^1 x^2 e^x \\, dx$", "e - 2"),
            ("Démontre que $\\sum_{k=1}^n k = \\frac{n(n+1)}{2}$", "récurrence"),
            ("Résous l'équation différentielle $y' - 2y = 0$", "Ce^{2x}"),
        ]
    },
    "Physique": {
        "beginner": [
            ("Un objet de masse $m = 2\\,\\text{kg}$ subit une force $F = 10\\,\\text{N}$. Quelle est son accélération ?", "5 m/s²"),
            ("Calcule l'énergie cinétique d'un objet de $1\\,\\text{kg}$ à $v = 4\\,\\text{m/s}$", "8 J"),
        ],
        "intermediate": [
            ("Un ressort de constante $k = 200\\,\\text{N/m}$ est comprimé de $5\\,\\text{cm}$. Quelle est l'énergie stockée ?", "0.25 J"),
            ("Calcule la période d'un pendule simple de longueur $L = 1\\,\\text{m}$ (g = 9.8)", "2.0 s"),
        ],
        "advanced": [
            ("Exprime l'équation de Schrödinger indépendante du temps pour une particule libre.", "−ℏ²/2m · d²ψ/dx² = Eψ"),
            ("Un circuit LC oscille. Quelle est la fréquence propre si $L = 0.1\\,\\text{H}$ et $C = 10\\,\\mu\\text{F}$ ?", "159 Hz"),
        ]
    },
    "Chimie": {
        "beginner": [
            ("Équilibre : $H_2 + O_2 \\rightarrow H_2O$", "2H₂ + O₂ → 2H₂O"),
            ("Quelle est la valence du carbone dans $CH_4$ ?", "4"),
        ],
        "intermediate": [
            ("Calcule le pH d'une solution de HCl à $0.01\\,\\text{mol/L}$", "2"),
            ("Donne la configuration électronique du fer (Z=26)", "[Ar] 3d⁶ 4s²"),
        ],
        "advanced": [
            ("Explique le mécanisme SN2 pour la réaction de $CH_3Br$ avec $OH^-$.", "attaque arrière, inversion de Walden"),
            ("Calcule la constante d'équilibre $K_c$ si $\\Delta G° = -17\\,\\text{kJ/mol}$ à 298 K", "1000"),
        ]
    }
}

FEEDBACK_CORRECT = [
    "Remarquable. Ta réponse est parfaitement correcte.",
    "C'est exact. Tu démontres une excellente compréhension de ce concept.",
    "Très bien. Poursuivons sur cette lancée.",
]
FEEDBACK_WRONG = [
    "Ce n'est pas tout à fait cela. Analysons ensemble.",
    "La réponse proposée comporte une erreur. Revenons sur la méthode.",
    "Pas exactement. Examine l'énoncé une nouvelle fois avec attention.",
]

CEREBRAS_API_KEY = "csk-w632ppkw4xvdywhyxwvfv2dk5kvhpt6n6jp3c9jx8hcwr386"
MODEL_NAME = "llama3.1-8b"

class AdaptiveChatbot:
    def __init__(self, subject: str, initial_level: str):
        self.subject = subject
        self.current_level = initial_level
        self.correct_streak = 0
        self.wrong_streak = 0
        self.pending_answer: Optional[str] = None
        self.exercise_count = 0
        self._used: set = set()
        
        # Initialize Cerebras client
        self.client = OpenAI(
            base_url="https://api.cerebras.ai/v1",
            api_key=CEREBRAS_API_KEY
        )

    def get_welcome_message(self) -> str:
        level_fr = {"beginner": "Débutant", "intermediate": "Intermédiaire", "advanced": "Avancé"}[self.current_level]
        intro = (
            f"Bienvenue dans votre espace d'apprentissage personnalisé en **{self.subject}**.\n\n"
            f"Votre parcours commence au niveau **{level_fr}**. "
            "Le système analysera vos performances en temps réel pour ajuster la complexité des défis proposés. "
            "Si vous progressez avec aisance, la difficulté augmentera ; si des obstacles surviennent, nous consoliderons vos acquis.\n\n"
        )
        exercise = self._generate_exercise()
        return intro + exercise

    def respond(self, user_input: str, history: List[Dict]) -> tuple[str, Optional[bool]]:
        if self.pending_answer is None:
            answer = self._ask_llm(user_input, history)
            exercise = self._generate_exercise()
            return f"{answer}\n\n---\n\n{exercise}", None

        correct = self._llm_evaluate(user_input, self.pending_answer)
        self._update_level(correct)
        self.pending_answer = None

        feedback = random.choice(FEEDBACK_CORRECT if correct else FEEDBACK_WRONG)
        if not correct:
            feedback += f"\n\nLa correction attendue était : **{self.pending_answer or ''}**"

        next_exercise = self._generate_exercise()
        level_notice = self._level_notice()

        return f"{feedback}{level_notice}\n\n---\n\n{next_exercise}", correct

    def _generate_exercise(self) -> str:
        self.exercise_count += 1
        return self._llm_exercise()

    def _update_level(self, correct: bool):
        idx = LEVELS.index(self.current_level)
        if correct:
            self.correct_streak += 1
            self.wrong_streak = 0
            if self.correct_streak >= 2 and idx < len(LEVELS) - 1:
                self.current_level = LEVELS[idx + 1]
                self.correct_streak = 0
        else:
            self.wrong_streak += 1
            self.correct_streak = 0
            if self.wrong_streak >= 2 and idx > 0:
                self.current_level = LEVELS[idx - 1]
                self.wrong_streak = 0

    def _level_notice(self) -> str:
        if self.correct_streak == 0 and self.wrong_streak == 0:
            level_fr = {"beginner": "Débutant", "intermediate": "Intermédiaire", "advanced": "Avancé"}[self.current_level]
            return f"\n\n*Adaptation du parcours : passage au niveau **{level_fr}***"
        return ""

    def _ask_llm(self, user_input: str, history: List[Dict]) -> str:
        system = (
            f"Tu es un précepteur d'élite, expert en {self.subject}. "
            f"L'élève est actuellement au niveau : {self.current_level}. "
            "Ton ton est professionnel, cultivé et encourageant. N'utilise quasiment pas d'emojis. "
            "Réponds en français. Utilise LaTeX ($...$) pour toute notation scientifique."
        )
        msgs = [{"role": "system", "content": system}]
        for m in history[-6:]:
            msgs.append({"role": m["role"], "content": m["content"]})
        msgs.append({"role": "user", "content": user_input})
        
        try:
            resp = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=msgs,
                max_tokens=600,
                temperature=0.7
            )
            return resp.choices[0].message.content
        except Exception as e:
            return f"Une erreur technique est survenue lors de la communication avec l'assistant. ({str(e)})"

    def _llm_exercise(self) -> str:
        level_fr = {"beginner": "débutant", "intermediate": "intermédiaire", "advanced": "avancé"}[self.current_level]
        prompt = (
            f"En tant qu'expert en {self.subject}, génère un exercice unique de niveau {level_fr}. "
            "Structure strictement attendue (sans texte superflu) :\n"
            "QUESTION: [énoncé complet avec LaTeX]\n"
            "REPONSE: [solution concise (un nombre ou une expression simple)]\n"
        )
        
        try:
            resp = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.8
            )
            text = resp.choices[0].message.content
            q_match = re.search(r"QUESTION:\s*(.+?)(?=REPONSE:|$)", text, re.DOTALL)
            a_match = re.search(r"REPONSE:\s*(.+)", text, re.DOTALL)
            
            if q_match and a_match:
                q = q_match.group(1).strip()
                self.pending_answer = a_match.group(1).strip()
                level_fr2 = {"beginner": "Débutant", "intermediate": "Intermédiaire", "advanced": "Avancé"}[self.current_level]
                return f"**Défi n°{self.exercise_count}** ({level_fr2})\n\n{q}\n\n*Veuillez saisir votre solution ci-dessous.*"
            else:
                return "Une difficulté technique empêche la génération du prochain défi."
        except:
            return "Une difficulté technique empêche la génération du prochain défi."

    def _llm_evaluate(self, user_answer: str, expected: str) -> bool:
        prompt = (
            f"L'élève a fourni : '{user_answer}' pour une réponse attendue de : '{expected}'. "
            "S'agit-il d'une réponse mathématiquement ou conceptuellement équivalente ? "
            "Répondez strictement par 'OUI' ou 'NON'."
        )
        try:
            resp = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=10,
                temperature=0.1
            )
            return "OUI" in resp.choices[0].message.content.upper()
        except:
            return user_answer.strip().lower() == expected.strip().lower()
