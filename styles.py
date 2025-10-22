#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk

class ModernStyles:
    def __init__(self):
        self.colors = {
            'bg_primary': '#0d1117',      
            'bg_secondary': '#161b22',    
            'bg_card': '#21262d',         
            'bg_hover': '#30363d',        
            'bg_active': '#484f58',       
            
            'text_primary': '#f0f6fc',    
            'text_secondary': '#8b949e',  
            'text_muted': '#6e7681',      
            'text_disabled': '#484f58',   
            
            'accent_primary': '#58a6ff',  
            'accent_success': '#3fb950',  
            'accent_danger': '#f85149',   
            'accent_warning': '#d29922',  
            
            'border_light': '#30363d',
            'border_dark': '#21262d',
            'border_accent': '#58a6ff',
        }
        
        self.fonts = {
            'title': ('Segoe UI', 16, 'bold'),
            'subtitle': ('Segoe UI', 11, 'bold'),
            'body': ('Segoe UI', 9),
            'body_bold': ('Segoe UI', 9, 'bold'),
            'small': ('Segoe UI', 8),
        }
        
    def apply_theme(self, root):
        root.configure(bg=self.colors['bg_primary'])
        
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('.',
            background=self.colors['bg_primary'],
            foreground=self.colors['text_primary'],
            borderwidth=0,
            focuscolor='none'
        )
        
        style.configure('Card.TFrame',
            background=self.colors['bg_card'],
            relief='flat',
            borderwidth=0
        )
        
        style.configure('Title.TLabel',
            background=self.colors['bg_card'],
            foreground=self.colors['accent_primary'],
            font=self.fonts['title']
        )
        
        style.configure('Body.TLabel',
            background=self.colors['bg_card'],
            foreground=self.colors['text_secondary'],
            font=self.fonts['body']
        )
        
        style.configure('Status.TLabel',
            background=self.colors['bg_card'],
            foreground=self.colors['accent_success'],
            font=self.fonts['body_bold']
        )
        
        style.configure('Section.TLabelframe',
            background=self.colors['bg_card'],
            borderwidth=1,
            relief='solid',
            bordercolor=self.colors['border_light']
        )
        
        style.configure('Section.TLabelframe.Label',
            background=self.colors['bg_card'],
            foreground=self.colors['text_primary'],
            font=self.fonts['subtitle']
        )
        
        style.configure('Primary.TButton',
            background=self.colors['accent_primary'],
            foreground=self.colors['bg_primary'],
            font=self.fonts['body_bold'],
            padding=(0, 12),
            relief='flat',
            borderwidth=0
        )
        
        style.map('Primary.TButton',
            background=[
                ('active', self._lighten_color(self.colors['accent_primary'], 15)),
                ('pressed', self._darken_color(self.colors['accent_primary'], 15)),
                ('disabled', self.colors['bg_hover'])
            ],
            foreground=[
                ('disabled', self.colors['text_disabled'])
            ]
        )
        
        style.configure('Secondary.TButton',
            background=self.colors['bg_secondary'],
            foreground=self.colors['text_primary'],
            font=self.fonts['body'],
            padding=(0, 8),
            relief='flat',
            borderwidth=1,
            bordercolor=self.colors['border_light']
        )
        
        style.map('Secondary.TButton',
            background=[
                ('active', self.colors['bg_hover']),
                ('pressed', self.colors['bg_active'])
            ]
        )
        
        style.configure('Icon.TButton',
            background=self.colors['bg_secondary'],
            foreground=self.colors['text_secondary'],
            font=self.fonts['body'],
            padding=(8, 8),
            relief='flat',
            borderwidth=0
        )
        
        style.map('Icon.TButton',
            background=[
                ('active', self.colors['bg_hover']),
                ('pressed', self.colors['bg_active'])
            ],
            foreground=[
                ('active', self.colors['accent_primary'])
            ]
        )
        
        style.configure('Modern.TEntry',
            fieldbackground=self.colors['bg_secondary'],
            background=self.colors['bg_secondary'],
            foreground=self.colors['text_primary'],
            borderwidth=1,
            relief='solid',
            bordercolor=self.colors['border_light'],
            insertcolor=self.colors['accent_primary'],
            padding=(12, 8)
        )
        
        style.map('Modern.TEntry',
            bordercolor=[
                ('focus', self.colors['accent_primary']),
                ('active', self.colors['border_accent'])
            ]
        )
        
        style.configure('Treeview',
            background=self.colors['bg_secondary'],
            foreground=self.colors['text_primary'],
            fieldbackground=self.colors['bg_secondary'],
            borderwidth=1,
            relief='solid',
            bordercolor=self.colors['border_light']
        )
        
        style.configure('Treeview.Heading',
            background=self.colors['bg_primary'],
            foreground=self.colors['text_primary'],
            font=self.fonts['body_bold'],
            relief='flat',
            borderwidth=1,
            bordercolor=self.colors['border_light']
        )
        
        style.map('Treeview',
            background=[('selected', self.colors['accent_primary'])],
            foreground=[('selected', self.colors['bg_primary'])]
        )
        
        style.map('Treeview.Heading',
            background=[
                ('active', self.colors['bg_hover'])
            ]
        )
        
        style.configure('Vertical.TScrollbar',
            background=self.colors['bg_secondary'],
            troughcolor=self.colors['bg_primary'],
            borderwidth=0,
            arrowcolor=self.colors['text_secondary'],
            darkcolor=self.colors['bg_secondary'],
            lightcolor=self.colors['bg_secondary']
        )
        
        style.map('Vertical.TScrollbar',
            background=[
                ('active', self.colors['bg_hover']),
                ('pressed', self.colors['bg_active'])
            ]
        )
        
        return style
        
    def _hex_to_rgb(self, hex_color):
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
    def _rgb_to_hex(self, rgb):
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
        
    def _lighten_color(self, hex_color, percent):
        rgb = self._hex_to_rgb(hex_color)
        lightened = tuple(min(255, int(c + (255 - c) * percent / 100)) for c in rgb)
        return self._rgb_to_hex(lightened)
        
    def _darken_color(self, hex_color, percent):
        rgb = self._hex_to_rgb(hex_color)
        darkened = tuple(max(0, int(c * (100 - percent) / 100)) for c in rgb)
        return self._rgb_to_hex(darkened)