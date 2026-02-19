#!/usr/bin/env python3
import pygame, sys, os, math, time
from datetime import datetime

# --- CONFIG ---
SCREEN_WIDTH = 480
SCREEN_HEIGHT = 800
FPS = 60

WALLPAPER_PATH = "/home/pi/wallpaper.jpg"

# Colors
WHITE = (255,255,255)
BLACK = (0,0,0)
GRAY = (40,40,40)
LIGHT_GRAY = (220,220,220)
BLUE = (50,150,255)
SHADOW = (0,0,0,100)

# Initialize
pygame.init()
pygame.font.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("RPI Phone UI")
clock = pygame.time.Clock()

# Load wallpaper
if os.path.exists(WALLPAPER_PATH):
    wallpaper = pygame.image.load(WALLPAPER_PATH)
    wallpaper = pygame.transform.scale(wallpaper, (SCREEN_WIDTH, SCREEN_HEIGHT))
else:
    wallpaper = None

# Fonts
font_large  = pygame.font.SysFont("Arial", 48)
font_medium = pygame.font.SysFont("Arial", 32)
font_small  = pygame.font.SysFont("Arial", 24)

# --- Helper Functions ---
def draw_rounded_rect(surf, rect, color, radius):
    """Draw rectangle with rounded corners"""
    x, y, w, h = rect
    pygame.draw.rect(surf, color, (x+radius, y, w-2*radius, h))
    pygame.draw.rect(surf, color, (x, y+radius, w, h-2*radius))
    pygame.draw.circle(surf, color, (x+radius, y+radius), radius)
    pygame.draw.circle(surf, color, (x+w-radius, y+radius), radius)
    pygame.draw.circle(surf, color, (x+radius, y+h-radius), radius)
    pygame.draw.circle(surf, color, (x+w-radius, y+h-radius), radius)

def make_icon(label, color, radius=16):
    """Create rounded icon with shadow"""
    surf = pygame.Surface((ICON_SIZE, ICON_SIZE), pygame.SRCALPHA)
    # Shadow
    shadow_surf = pygame.Surface((ICON_SIZE, ICON_SIZE), pygame.SRCALPHA)
    draw_rounded_rect(shadow_surf, (4,4,ICON_SIZE-4,ICON_SIZE-4), SHADOW, radius)
    surf.blit(shadow_surf, (0,0))
    # Icon
    draw_rounded_rect(surf, (0,0,ICON_SIZE-4,ICON_SIZE-4), color, radius)
    # Label
    txt = font_small.render(label, True, BLACK)
    txt_rect = txt.get_rect(center=(ICON_SIZE//2, ICON_SIZE//2))
    surf.blit(txt, txt_rect)
    return surf

# Icon config
ICON_SIZE = 80
icons = {
    "clock": make_icon("CLK", BLUE),
    "dialer": make_icon("TEL", LIGHT_GRAY),
    "settings": make_icon("SET", GRAY),
    "gallery": make_icon("PIC", WHITE)
}

# App states
APP_HOME     = "home"
APP_CLOCK    = "clock"
APP_SETTINGS = "settings"
APP_GALLERY  = "gallery"
APP_DIALER   = "dialer"

current_app = APP_HOME

# Dialer input
dial_input = ""

# Settings
settings_volume = 50

# Gallery
gallery_images = []
gallery_index  = 0

# Buttons
class Button:
    def __init__(self,x,y,w,h,text,callback):
        self.rect = pygame.Rect(x,y,w,h)
        self.text = text
        self.callback = callback
    def draw(self,surf):
        draw_rounded_rect(surf,self.rect,LIGHT_GRAY,10)
        txt = font_small.render(self.text, True, BLACK)
        surf.blit(txt, txt.get_rect(center=self.rect.center))
    def check(self,pos):
        if self.rect.collidepoint(pos):
            self.callback()

# -------------------
# DRAW FUNCTIONS
# -------------------

def draw_home():
    screen.fill(BLACK)
    if wallpaper:
        screen.blit(wallpaper,(0,0))
    # Clock
    now = datetime.now()
    timestr = now.strftime("%H:%M")
    datestr = now.strftime("%a %d %b")
    screen.blit(font_large.render(timestr, True, WHITE),(20,20))
    screen.blit(font_medium.render(datestr, True, WHITE),(20,90))
    # Icons
    spacing = 30
    xoffset = (SCREEN_WIDTH - (ICON_SIZE*4 + spacing*3))//2
    y = 250
    for i,name in enumerate(["clock","dialer","settings","gallery"]):
        x = xoffset + i*(ICON_SIZE + spacing)
        screen.blit(icons[name], (x,y))
        lbl = font_small.render(name.capitalize(), True, WHITE)
        screen.blit(lbl, (x + ICON_SIZE//2 - lbl.get_width()//2, y + ICON_SIZE + 5))

def draw_clock_app():
    screen.fill(BLACK)
    screen.blit(font_large.render("Clock", True, WHITE),(20,20))
    now = datetime.now()
    timestr = now.strftime("%H:%M:%S")
    screen.blit(font_large.render(timestr, True, BLUE),(20,100))

def draw_settings_app():
    global settings_volume
    screen.fill(BLACK)
    screen.blit(font_large.render("Settings", True, WHITE),(20,20))
    vol_label = font_medium.render(f"Volume: {settings_volume}", True, WHITE)
    screen.blit(vol_label,(20,100))
    up_btn = Button(20,180,80,50,"+", lambda: change_volume(5))
    down_btn = Button(120,180,80,50,"-", lambda: change_volume(-5))
    up_btn.draw(screen)
    down_btn.draw(screen)

def draw_dialer_app():
    global dial_input
    screen.fill(BLACK)
    screen.blit(font_large.render("Dialer", True, WHITE),(20,20))
    screen.blit(font_large.render(dial_input, True, WHITE),(20,100))
    # Numbers
    nums = ["1","2","3","4","5","6","7","8","9","*","0","#"]
    bx, by = 40, 180
    btns = []
    for i,n in enumerate(nums):
        x = bx + (i%3)*(ICON_SIZE + 20)
        y = by + (i//3)*(ICON_SIZE + 20)
        btn = Button(x,y,ICON_SIZE,ICON_SIZE,n, lambda n=n: dial_button_press(n))
        btn.draw(screen)
        btns.append(btn)
    # Call button
    call_btn = Button(140, 520, 200, 60, "Call", dial_call)
    call_btn.draw(screen)

def draw_gallery_app():
    screen.fill(BLACK)
    screen.blit(font_large.render("Gallery", True, WHITE),(20,20))
    if gallery_images:
        img = gallery_images[gallery_index]
        iw, ih = img.get_size()
        scale = min((SCREEN_WIDTH-40)/iw,(SCREEN_HEIGHT-120)/ih)
        img2 = pygame.transform.scale(img,(int(iw*scale),int(ih*scale)))
        screen.blit(img2,(20,100))
    else:
        screen.blit(font_small.render("No images", True, WHITE),(20,100))

# -------------------
# EVENT HANDLERS
# -------------------

def dial_button_press(n):
    global dial_input
    dial_input += n

def dial_call():
    global dial_input
    print("Calling:", dial_input)
    dial_input = ""

def change_volume(v):
    global settings_volume
    settings_volume = max(0,min(100,settings_volume+v))

def home_tap(x,y):
    global current_app
    y0 = 250
    spacing = 30
    xoffset = (SCREEN_WIDTH - (ICON_SIZE*4 + spacing*3))//2
    for i,name in enumerate(["clock","dialer","settings","gallery"]):
        xr = xoffset + i*(ICON_SIZE + spacing)
        rect = pygame.Rect(xr, y0, ICON_SIZE, ICON_SIZE)
        if rect.collidepoint((x,y)):
            current_app = {"clock":APP_CLOCK,"dialer":APP_DIALER,"settings":APP_SETTINGS,"gallery":APP_GALLERY}[name]

# -------------------
# MAIN LOOP
# -------------------

running = True
while running:
    clock.tick(FPS)
    # Draw
    if current_app == APP_HOME:
        draw_home()
    elif current_app == APP_CLOCK:
        draw_clock_app()
    elif current_app == APP_DIALER:
        draw_dialer_app()
    elif current_app == APP_SETTINGS:
        draw_settings_app()
    elif current_app == APP_GALLERY:
        draw_gallery_app()
    pygame.display.flip()

    # Events
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            running=False
        if ev.type == pygame.MOUSEBUTTONDOWN:
            mx,my = pygame.mouse.get_pos()
            if current_app == APP_HOME:
                home_tap(mx,my)
            elif current_app == APP_SETTINGS:
                if 20<mx<100 and 180<my<230: change_volume(5)
                if 120<mx<200 and 180<my<230: change_volume(-5)
            elif current_app == APP_DIALER:
                bx, by = 40, 180
                for i,n in enumerate(["1","2","3","4","5","6","7","8","9","*","0","#"]):
                    x = bx + (i%3)*(ICON_SIZE + 20)
                    y = by + (i//3)*(ICON_SIZE + 20)
                    if x<mx<x+ICON_SIZE and y<my<y+ICON_SIZE: dial_button_press(n)
                if 140<mx<340 and 520<my<580: dial_call()
            else:
                current_app = APP_HOME

pygame.quit()
sys.exit()
