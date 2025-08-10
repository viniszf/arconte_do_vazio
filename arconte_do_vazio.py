# arconte_do_vazio_v10.3.py
# A Edição das Missões - Com correção de erro de cor e áudio.

import pygame
import cv2
import mediapipe as mp
import numpy as np
import math
import random
import time
import os

# --- 1. CONFIGURAÇÃO E INICIALIZAÇÃO ---
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1280, 720
WHITE = pygame.Color('white')
BLACK = pygame.Color('black')
RED = pygame.Color(255, 50, 50)
BLUE = pygame.Color(50, 50, 255)
GREEN = pygame.Color(50, 255, 50)
PURPLE = pygame.Color(138, 43, 226)
GRAY = pygame.Color(160, 160, 160)
YELLOW = pygame.Color(255, 255, 0)
ORANGE = pygame.Color(255, 165, 0)
DARK_GRAY = pygame.Color(40, 40, 40)
CYAN = pygame.Color(0, 255, 255)
DARK_PURPLE = pygame.Color(48, 25, 52)
LEAF_GREEN = pygame.Color(34, 139, 34)
GOLD = pygame.Color(255, 215, 0)

# --- [CORREÇÃO DE ÁUDIO] ---
# Adicione os nomes dos seus arquivos de áudio aqui.
# Eles devem estar na mesma pasta que este script.
CONFIG = {
    "audio": {
        "portal": "portal.wav",
        "drop": "drop.wav",
        "repel": "repel.wav",
        "grab": "grab.wav",
        "react": "react.wav",
        "mission_complete": "mission_complete.wav"
    }
}

SYMBOLS = {
    "FOGO": "🔥", "PEDRA": "🗿", "ENERGIA": "⚡",
    "VENTO": "💨", "SOMBRA": "🌑", "FOLHA": "🌿"
}

# --- 2. CLASSES DE EFEITOS E UI ---
class Particle:
    def __init__(self): self.active = False
    def activate(self, pos, color, life, size, vel=None, gravity=0.0):
        self.pos, self.color, self.max_life, self.size = pygame.Vector2(pos), color, life, size
        self.vel = pygame.Vector2(random.uniform(-2, 2), random.uniform(-2, 2)) if vel is None else vel
        self.gravity = gravity; self.life = life; self.active = True
        return self
    def update(self):
        if self.active:
            self.vel.y += self.gravity
            self.pos += self.vel; self.life -= 1
            if self.life <= 0: self.active = False
    def draw(self, surface):
        if self.active:
            progress = self.life / self.max_life; radius = int(self.size * progress)
            if radius > 0: pygame.draw.circle(surface, self.color.lerp(BLACK, 1 - progress), self.pos, radius)

class Button:
    def __init__(self, text, pos, font):
        self.text, self.pos, self.font = text, pos, font
        self.rect = pygame.Rect(pos[0], pos[1], 350, 70); self.hovered = False
    def draw(self, surface):
        color = ORANGE if self.hovered else GRAY
        pygame.draw.rect(surface, color, self.rect, 0, 10)
        pygame.draw.rect(surface, WHITE, self.rect, 4, 10)
        text_surf = self.font.render(self.text, True, WHITE)
        surface.blit(text_surf, text_surf.get_rect(center=self.rect.center))
    def check_hover(self, pos): self.hovered = self.rect.collidepoint(pos) if pos else False

# --- 3. CLASSES DE ENTIDADES DO JOGO ---
class Eco:
    def __init__(self): self.active = False
    def activate(self, pos, eco_type, color, radius):
        self.pos, self.vel, self.acc = pygame.Vector2(pos), pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1)), pygame.Vector2(0, 0.08)
        self.radius, self.eco_type, self.color = radius, eco_type, color
        self.grabbed, self.mass, self.active = False, 1.0, True
        return self
    def get_rect(self): return pygame.Rect(self.pos.x - self.radius, self.pos.y - self.radius, self.radius * 2, self.radius * 2)
    def apply_force(self, force): self.vel += force / self.mass
    def update(self):
        if self.active and not self.grabbed:
            self.vel += self.acc; self.pos += self.vel
            if not (self.radius < self.pos.x < WIDTH - self.radius): self.vel.x *= -0.8
            if self.pos.y > HEIGHT + self.radius * 2: self.active = False
    def draw(self, surface): pass
    def draw_glow(self, surface): pass

# --- [VISUAIS APRIMORADOS] ---
class EcoFogo(Eco):
    def activate(self, pos): return super().activate(pos, "FOGO", RED, 28)
    def draw_glow(self, surface):
        if self.active:
            pulse_size = self.radius * (1 + math.sin(time.time() * 10) * 0.1)
            pygame.draw.circle(surface, ORANGE, self.pos, int(pulse_size))
            pygame.draw.circle(surface, YELLOW, self.pos, int(pulse_size * 0.6))
            if random.random() < 0.5:
                p_pos = self.pos + pygame.Vector2(random.uniform(-self.radius, self.radius), random.uniform(-self.radius, self.radius))
                p_vel = pygame.Vector2(random.uniform(-0.5, 0.5), random.uniform(-2, -1))
                game.create_particle(p_pos, random.choice([RED, ORANGE, YELLOW]), 20, random.randint(2, 5), p_vel, gravity=-0.05)

class EcoPedra(Eco):
    def activate(self, pos):
        super().activate(pos, "PEDRA", GRAY, 28); self.acc = pygame.Vector2(0, 0.2); self.mass = 3.0
        self.shape = [pygame.Vector2(math.cos(a), math.sin(a)) * (self.radius + random.uniform(-8, 8)) for a in np.linspace(0, 2*math.pi, 12)]
        return self
    def draw(self, surface):
        if self.active:
            points = [self.pos + p for p in self.shape]
            pygame.draw.polygon(surface, self.color, points); pygame.draw.polygon(surface, BLACK, points, 3)
            for i in range(len(points) - 1):
                if i % 3 == 0: pygame.draw.line(surface, BLACK, self.pos, points[i], 1)

class EcoEnergia(Eco):
    def activate(self, pos): return super().activate(pos, "ENERGIA", BLUE, 22)
    def draw_glow(self, surface):
        if self.active:
            aura_radius = self.radius * (1.5 + math.sin(time.time() * 5) * 0.4)
            aura_surf = pygame.Surface((aura_radius * 2, aura_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(aura_surf, (BLUE.r, BLUE.g, BLUE.b, 80), (aura_radius, aura_radius), aura_radius)
            surface.blit(aura_surf, self.pos - pygame.Vector2(aura_radius, aura_radius))
            pygame.draw.circle(surface, WHITE, self.pos, self.radius)
            if random.random() < 0.4:
                start = self.pos + pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1)).normalize() * self.radius
                end = self.pos + pygame.Vector2(random.uniform(-1,1), random.uniform(-1,1)).normalize() * self.radius * random.uniform(1.1, 1.3)
                pygame.draw.line(surface, CYAN, start, end, 2)

class EcoVento(Eco):
    def activate(self, pos):
        super().activate(pos, "VENTO", CYAN, 30); self.acc = pygame.Vector2(0, -0.01); self.mass = 0.4
        return self
    def update(self):
        super().update()
        if self.active:
            if not self.grabbed: self.vel.x += random.uniform(-0.1, 0.1)
            if random.random() < 0.8:
                p_pos = self.pos + pygame.Vector2(random.uniform(-15, 15), random.uniform(-15, 15))
                game.create_particle(p_pos, random.choice([CYAN, WHITE]), 25, random.randint(1, 4), self.vel * -0.2)
    def draw_glow(self, surface):
        if self.active:
            # --- [CORREÇÃO DO ERRO] ---
            # O erro (*WHITE, 50) criava uma tupla de 5 elementos.
            # A forma correta é usar os componentes r, g, b da cor e adicionar o alfa.
            pygame.draw.circle(surface, (WHITE.r, WHITE.g, WHITE.b, 50), self.pos, self.radius, 2)

class EcoSombra(Eco):
    def activate(self, pos):
        super().activate(pos, "SOMBRA", DARK_PURPLE, 25); self.acc = pygame.Vector2(0, 0.15); self.mass = 2.0
        return self
    def draw_glow(self, surface):
        if self.active:
            for i in range(5):
                angle = time.time() * 2 + i * (2 * math.pi / 5)
                len_factor = 1.5 + math.sin(time.time() * 3 + i) * 0.4
                start = self.pos
                end = self.pos + pygame.Vector2(math.cos(angle), math.sin(angle)) * self.radius * len_factor
                mid = start.lerp(end, 0.5) + pygame.Vector2(math.sin(angle*2), math.cos(angle*2)) * 15
                pygame.draw.line(surface, PURPLE, start, mid, 2)
                pygame.draw.line(surface, PURPLE, mid, end, 2)
    def draw(self, surface):
        if self.active: pygame.draw.circle(surface, self.color, self.pos, self.radius)

class EcoFolha(Eco):
    def activate(self, pos):
        super().activate(pos, "FOLHA", LEAF_GREEN, 22); self.acc = pygame.Vector2(0, 0.03); self.mass = 0.7
        self.angle = random.uniform(0, 360)
        return self
    def update(self):
        super().update()
        if self.active and not self.grabbed:
            self.pos.x += math.sin(self.pos.y / 30 + self.angle) * 1.5
            self.angle += 0.05
    def draw(self, surface):
        if self.active:
            rect = pygame.Rect(0, 0, self.radius * 2, self.radius * 2)
            rect.center = self.pos
            rotated_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(rotated_surf, self.color, (0, 0, rect.width, rect.height))
            pygame.draw.line(rotated_surf, BLACK, (rect.width/2, 5), (rect.width/2, rect.height-5), 2)
            final_surf = pygame.transform.rotate(rotated_surf, self.angle)
            new_rect = final_surf.get_rect(center=rect.center)
            surface.blit(final_surf, new_rect)

class Runa:
    def __init__(self, pos, type):
        self.rect, self.type, self.active, self.active_time = pygame.Rect(pos[0], pos[1], 100, 100), type, False, 0
    def check(self, eco_rect): return not self.active and self.rect.colliderect(eco_rect)
    def update(self):
        if self.active and time.time() - self.active_time > 1.5: self.active = False
    def draw(self, surface, font):
        color = GREEN if self.active else GRAY
        pygame.draw.rect(surface, color, self.rect, 5, 15)
        text = font.render(SYMBOLS.get(self.type, "?"), True, color)
        surface.blit(text, text.get_rect(center=self.rect.center))

class Arconte:
    def __init__(self):
        self.mp_hands = mp.solutions.hands; self.hands = self.mp_hands.Hands(min_detection_confidence=0.7, max_num_hands=1)
        self.landmarks, self.gesture = None, "NONE"
    def process_frame(self, frame):
        frame.flags.writeable=False; frame_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB); results=self.hands.process(frame_rgb); frame.flags.writeable=True
        self.landmarks = results.multi_hand_landmarks[0] if results.multi_hand_landmarks else None; self._classify_gesture()
    def _classify_gesture(self):
        if not self.landmarks: self.gesture = "NONE"; return
        thumb, index = self.landmarks.landmark[4], self.landmarks.landmark[8]
        if math.hypot(thumb.x - index.x, thumb.y - index.y) < 0.07: self.gesture = "PINCH"; return
        mcp, tips = [5,9,13,17], [8,12,16,20]
        if all(self.landmarks.landmark[t].y > self.landmarks.landmark[m].y for t,m in zip(tips, mcp)): self.gesture = "FIST"; return
        self.gesture = "OPEN"
    def get_cursor(self):
        if not self.landmarks: return None
        return pygame.Vector2(self.landmarks.landmark[8].x * WIDTH, self.landmarks.landmark[8].y * HEIGHT)
    def release(self): self.hands.close()

class MissionManager:
    def __init__(self, game):
        self.game = game
        self.missions = [
            {'type': 'collect', 'element': 'FOGO', 'target': 3, 'reward': {'type': 'score', 'value': 100}, 'desc': 'Colete 3 Ecos de Fogo'},
            {'type': 'collect', 'element': 'PEDRA', 'target': 3, 'reward': {'type': 'score', 'value': 100}, 'desc': 'Colete 3 Ecos de Pedra'},
            {'type': 'collect', 'element': 'ENERGIA', 'target': 3, 'reward': {'type': 'score', 'value': 100}, 'desc': 'Colete 3 Ecos de Energia'},
            {'type': 'collect', 'element': 'VENTO', 'target': 3, 'reward': {'type': 'score', 'value': 100}, 'desc': 'Colete 3 Ecos de Vento'},
            {'type': 'collect', 'element': 'SOMBRA', 'target': 3, 'reward': {'type': 'score', 'value': 100}, 'desc': 'Colete 3 Ecos de Sombra'},
            {'type': 'collect', 'element': 'FOLHA', 'target': 3, 'reward': {'type': 'score', 'value': 100}, 'desc': 'Colete 3 Ecos de Folha'},
            {'type': 'combo', 'target': 5, 'reward': {'type': 'score', 'value': 250}, 'desc': 'Alcance um combo de 5x'},
            {'type': 'combo', 'target': 10, 'reward': {'type': 'life', 'value': 1}, 'desc': 'Alcance um combo de 10x!'},
            {'type': 'score_milestone', 'target': 1000, 'reward': {'type': 'life', 'value': 1}, 'desc': 'Alcance 1000 pontos!'},
        ]
        self.current_mission = None
        self.progress = 0
        self.last_mission_desc = ""

    def new_mission(self):
        possible_missions = [m for m in self.missions if m['desc'] != self.last_mission_desc]
        self.current_mission = random.choice(possible_missions)
        self.last_mission_desc = self.current_mission['desc']
        self.progress = 0
        if self.current_mission['type'] == 'score_milestone':
            self.progress = self.game.score

    def update(self, event_type=None, value=None):
        if not self.current_mission: return
        mission_type = self.current_mission['type']
        if mission_type == 'collect' and event_type == 'collect' and self.current_mission['element'] == value:
            self.progress += 1
        elif mission_type == 'combo' and event_type == 'combo_update':
            self.progress = value
        elif mission_type == 'score_milestone' and event_type == 'score_update':
            self.progress = value
        if self.progress >= self.current_mission['target']:
            self.complete_mission()

    def complete_mission(self):
        reward = self.current_mission['reward']
        if reward['type'] == 'score': self.game.score += reward['value']
        elif reward['type'] == 'life': self.game.lives = min(5, self.game.lives + reward['value'])
        self.game.play_sound("mission_complete")
        self.game.create_mission_complete_effect(self.current_mission['desc'])
        self.new_mission()

    def get_display_text(self):
        if not self.current_mission: return ""
        desc = self.current_mission['desc']
        if self.current_mission['type'] != 'score_milestone':
                return f"Missão: {desc} ({self.progress}/{self.current_mission['target']})"
        return f"Missão: {desc}"

# --- 4. CLASSE PRINCIPAL DO JOGO ---
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT)); pygame.display.set_caption("Arconte do Vazio v10.3 - Corrigido")
        self.clock = pygame.time.Clock(); self.font = pygame.font.SysFont('Segoe UI', 30, True); self.font_lg = pygame.font.SysFont('Segoe UI', 80, True); self.font_symbols = pygame.font.SysFont('Segoe UI Symbol', 40); self.font_mission = pygame.font.SysFont('Segoe UI', 24, True)
        self.game_state = "START_MENU"
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened(): self.game_state = "ERROR"
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH); self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
        self.arconte = Arconte()
        self.pools = {
            "ecos": [EcoFogo(), EcoPedra(), EcoEnergia(), EcoVento(), EcoSombra(), EcoFolha()],
            "particles": [Particle() for _ in range(500)],
        }
        self.active_ecos, self.active_particles = [], []
        self.menu_buttons = [Button("Iniciar Jogo", (WIDTH/2 - 175, HEIGHT/2 - 60), self.font), Button("Sair", (WIDTH/2 - 175, HEIGHT/2 + 40), self.font)]
        self.glow_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.mission_manager = MissionManager(self)
        self.mission_effect = None
        self.load_sounds()
        self.reset_game_vars()

    def reset_game_vars(self):
        self.score, self.lives, self.combo, self.grabbed = 0, 5, 0, None
        self.last_spawn, self.last_repel, self.last_hands_time = time.time(), 0, 0
        self.spawn_interval, self.max_ecos = 3.0, 6
        for item_list in [self.active_ecos, self.active_particles]:
            for item in item_list: item.active = False
        eco_types = ["FOGO", "PEDRA", "ENERGIA", "VENTO", "SOMBRA", "FOLHA"]
        random.shuffle(eco_types)
        
        num_runas = len(eco_types)
        runa_width = 100
        gap = 20
        total_runas_width = (num_runas * runa_width) + ((num_runas - 1) * gap)
        base_x = (WIDTH - total_runas_width) / 2
        base_y = HEIGHT - 150
        positions = [(base_x + i * (runa_width + gap), base_y) for i in range(num_runas)]
        self.runas = [Runa(pos, type) for pos, type in zip(positions, eco_types)]
        
        self.portal_pos = pygame.Vector2(WIDTH/2, 120); self.portal_radius = 60
        self.mission_manager.new_mission()

    def load_sounds(self):
        self.sounds = {}
        if "audio" in CONFIG:
            for name, file in CONFIG["audio"].items():
                if file and os.path.exists(file):
                    try: self.sounds[name] = pygame.mixer.Sound(file)
                    except pygame.error as e: print(f"Erro ao carregar o som '{name}': {e}"); self.sounds[name] = None
                else:
                    if file: print(f"Aviso: Arquivo de som não encontrado: '{file}'")
                    self.sounds[name] = None
    def play_sound(self, name):
        if name in self.sounds and self.sounds[name]: self.sounds[name].play()

    def get_from_pool(self, pool_name, klass=None):
        pool = self.pools[pool_name]
        for item in pool:
            if not item.active and (klass is None or isinstance(item, klass)): return item
        if klass: new_item = klass(); pool.append(new_item); return new_item
        return None

    def run(self):
        if self.sounds.get("portal"): self.sounds["portal"].play(-1)
        while self.game_state != "QUIT":
            for event in pygame.event.get():
                if event.type == pygame.QUIT: self.game_state = "QUIT"
                if self.game_state == "GAME_OVER" and event.type == pygame.KEYDOWN: self.game_state = "START_MENU"
            state_method = getattr(self, f"run_{self.game_state.lower()}", self.run_playing)
            state_method()
            self.clock.tick(60); pygame.display.flip()
        self.quit()
    
    def run_start_menu(self):
        self.screen.fill(DARK_GRAY)
        title = self.font_lg.render("Arconte do Vazio", True, WHITE); self.screen.blit(title, title.get_rect(center=(WIDTH/2, HEIGHT/4)))
        success, frame = self.cap.read()
        if success: self.arconte.process_frame(cv2.flip(frame, 1))
        cursor = self.arconte.get_cursor()
        for button in self.menu_buttons: button.check_hover(cursor); button.draw(self.screen)
        if cursor: pygame.draw.circle(self.screen, YELLOW, cursor, 15, 3)
        if self.arconte.gesture == "PINCH" and time.time() - getattr(self, "last_click", 0) > 1:
            if self.menu_buttons[0].hovered: self.reset_game_vars(); self.game_state = "PLAYING"
            if self.menu_buttons[1].hovered: self.game_state = "QUIT"
            self.last_click = time.time()

    def run_playing(self):
        if self.lives <= 0: self.game_state = "GAME_OVER"; return
        success, frame = self.cap.read()
        if not success: self.game_state = "ERROR"; return
        self.camera_frame = cv2.flip(frame, 1)
        if time.time() - self.last_hands_time > 1 / 30:
            self.arconte.process_frame(self.camera_frame); self.last_hands_time = time.time()
        self.handle_interaction(); self.spawn_ecos(); self.update_difficulty()
        self.active_ecos = [e for e in self.active_ecos if e.active]
        self.active_particles = [p for p in self.active_particles if p.active]
        for group in [self.active_ecos, self.runas, self.active_particles]:
            for item in group: item.update()
        self.draw_playing()

    def run_game_over(self):
        self.draw_playing()
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); s.fill((0,0,0,200)); self.screen.blit(s, (0,0))
        text = self.font_lg.render("FIM DE JOGO", True, RED); self.screen.blit(text, text.get_rect(center=(WIDTH/2, HEIGHT/2 - 50)))
        score_text = self.font.render(f"Pontuação Final: {self.score}", True, WHITE); self.screen.blit(score_text, score_text.get_rect(center=(WIDTH/2, HEIGHT/2 + 50)))
        restart_text = self.font.render("Pressione qualquer tecla para reiniciar", True, GRAY); self.screen.blit(restart_text, restart_text.get_rect(center=(WIDTH/2, HEIGHT/2 + 120)))

    def run_error(self):
        self.screen.fill(BLACK)
        text = self.font.render("ERRO: Não foi possível acessar a câmera.", True, RED); self.screen.blit(text, text.get_rect(center=(WIDTH/2, HEIGHT/2)))

    def handle_interaction(self):
        cursor = self.arconte.get_cursor()
        if self.grabbed:
            if cursor: self.grabbed.pos.update(cursor)
            for runa in self.runas:
                if runa.check(self.grabbed.get_rect()):
                    eco = self.grabbed; self.grabbed = None
                    if runa.type == eco.eco_type:
                        self.score += 10 * (1 + self.combo // 5); self.combo += 1
                        self.mission_manager.update('collect', eco.eco_type)
                        self.mission_manager.update('combo_update', self.combo)
                        self.mission_manager.update('score_update', self.score)
                        self.play_sound("drop"); self.create_explosion(runa.rect.center, GREEN)
                        runa.active = True; runa.active_time = time.time()
                    else:
                        self.lives -= 1; self.combo = 0
                        self.mission_manager.update('combo_update', self.combo)
                        self.play_sound("drop"); self.create_explosion(runa.rect.center, RED, 50)
                    eco.active = False
                    return
        if not cursor:
            if self.grabbed: self.grabbed.grabbed = False; self.grabbed = None
            return
        
        gesture = self.arconte.gesture
        if gesture == "PINCH" and not self.grabbed:
            for eco in sorted(self.active_ecos, key=lambda e: e.pos.distance_to(cursor)):
                if not eco.grabbed and eco.pos.distance_to(cursor) < eco.radius + 20:
                    self.grabbed = eco; eco.grabbed = True; self.play_sound("grab"); break
        elif gesture != "PINCH" and self.grabbed:
             self.grabbed.grabbed = False; self.grabbed = None
        elif gesture == "FIST" and time.time() - self.last_repel > 1.5:
            if self.grabbed: self.grabbed.grabbed = False; self.grabbed = None
            self.play_sound("repel"); self.last_repel = time.time()
            for eco in self.active_ecos:
                dist_vec = eco.pos - cursor
                if dist_vec.length_squared() > 0 and dist_vec.length() < 250:
                    eco.apply_force(dist_vec.normalize() * 12)

    def spawn_ecos(self):
        if len(self.active_ecos) < self.max_ecos and time.time() - self.last_spawn > self.spawn_interval:
            eco_class_list = [EcoFogo, EcoPedra, EcoEnergia, EcoVento, EcoSombra, EcoFolha]
            klass = random.choice(eco_class_list)
            eco = self.get_from_pool("ecos", klass)
            if eco:
                eco.activate(self.portal_pos)
                self.active_ecos.append(eco); self.last_spawn = time.time()
                self.create_explosion(self.portal_pos, YELLOW, 15)

    def update_difficulty(self):
        self.spawn_interval = max(0.5, 3.0 - self.score / 80.0)
        self.max_ecos = min(20, 6 + self.score // 50)

    def create_particle(self, pos, color, life, size, vel=None, gravity=0.0):
        p = self.get_from_pool("particles", Particle)
        if p: p.activate(pos, color, life, size, vel, gravity); self.active_particles.append(p)
    
    def create_explosion(self, pos, color, num=30):
        for _ in range(num): self.create_particle(pos, color, random.randint(20,50), random.randint(2,8))

    def create_mission_complete_effect(self, text):
        self.mission_effect = {'text': f"Missão Cumprida: {text}!", 'time': time.time()}
        for i in range(100):
            angle = (i/100) * (2*math.pi)
            vel = pygame.Vector2(math.cos(angle), math.sin(angle)) * random.uniform(2, 6)
            self.create_particle((WIDTH/2, HEIGHT/2), random.choice([GOLD, YELLOW, WHITE]), 60, random.randint(3,7), vel)

    def draw_playing(self):
        if hasattr(self, 'camera_frame'):
            frame_rgb = cv2.cvtColor(self.camera_frame, cv2.COLOR_BGR2RGB)
            pygame_frame = pygame.surfarray.make_surface(np.rot90(frame_rgb)); self.screen.blit(pygame.transform.flip(pygame_frame, True, False), (0, 0))
        
        self.glow_surface.fill((0,0,0,0))
        self.draw_portal(self.glow_surface)
        for eco in self.active_ecos: eco.draw_glow(self.glow_surface)
        cursor = self.arconte.get_cursor()
        if cursor:
            # Desenha o cursor com base no gesto
            gesture = self.arconte.gesture
            cursor_color = YELLOW
            if gesture == "PINCH": cursor_color = GREEN
            elif gesture == "FIST": cursor_color = RED
            pygame.draw.circle(self.glow_surface, cursor_color, cursor, 15, 4)

        
        self.screen.blit(self.glow_surface, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
        for p in self.active_particles: p.draw(self.screen)
        for runa in self.runas: runa.draw(self.screen, self.font_symbols)
        for eco in self.active_ecos: eco.draw(self.screen)
        
        score_text = self.font.render(f"PONTOS: {self.score}", True, WHITE); self.screen.blit(score_text, (20, HEIGHT - 100))
        if self.combo > 1:
            combo_text = self.font.render(f"COMBO: {self.combo}", True, ORANGE); self.screen.blit(combo_text, (20, HEIGHT - 60))
        lives_text = self.font.render("❤️" * self.lives, True, RED); self.screen.blit(lives_text, (WIDTH - lives_text.get_width() - 20, 20))
        
        mission_text = self.mission_manager.get_display_text()
        mission_surf = self.font_mission.render(mission_text, True, WHITE)
        self.screen.blit(mission_surf, mission_surf.get_rect(centerx=WIDTH/2, y=20))
        
        if self.mission_effect and time.time() - self.mission_effect['time'] < 2.0:
            effect_surf = self.font.render(self.mission_effect['text'], True, GOLD)
            self.screen.blit(effect_surf, effect_surf.get_rect(center=(WIDTH/2, HEIGHT/2)))
        else:
            self.mission_effect = None

    def draw_portal(self, surface):
        angle = time.time() * 100
        for i in range(40):
            a = math.radians(angle + i * 9); d = self.portal_radius * (1 + math.sin(time.time()*2 + i) * 0.2)
            pos = self.portal_pos + pygame.Vector2(math.cos(a), math.sin(a)) * d
            pygame.draw.circle(surface, PURPLE, pos, random.randint(2, 6))
        pygame.draw.circle(surface, PURPLE.lerp(WHITE, 0.5), self.portal_pos, self.portal_radius, 10)

    def quit(self):
        self.cap.release(); self.arconte.release(); pygame.quit(); exit()

# --- 5. PONTO DE ENTRADA DO PROGRAMA ---
if __name__ == "__main__":
    game = Game()
    game.run()
