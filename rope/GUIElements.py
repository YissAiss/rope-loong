import os
import tkinter as tk
from PIL import Image, ImageTk

from  rope.Dicts import DEFAULT_DATA, mode_display
import rope.Styles as style
from rope import Theme


_ICON_CACHE = {}


def _resolve_path(path):
    try:
        from rope import Compat
        candidate = Compat.app_path(path)
        if os.path.isfile(candidate):
            return candidate
    except Exception:
        pass
    return path


def _scaled_icon(path, height):
    height = int(height)
    key = (path, height)
    icon = _ICON_CACHE.get(key)
    if icon is not None:
        return icon
    img = Image.open(_resolve_path(path)).convert('RGBA')
    box = img.split()[-1].getbbox()
    if box:
        img = img.crop(box)
    width = max(1, int(round(img.width * float(height) / max(1, img.height))))
    icon = ImageTk.PhotoImage(img.resize((width, height), Image.LANCZOS))
    _ICON_CACHE[key] = icon
    return icon


class Layout():

    def __init__(self, width, size=None, top=8):
        self.width = int(width)
        self.font = tk.font.Font(family=Theme.get_font_family(),
                                 size=size or Theme.SIZE_NORMAL,
                                 weight='normal')
        self._fonts = {int(self.font.cget('size')): self.font}
        self.line_h = int(self.font.metrics('linespace'))
        self.ctrl_h = max(20, self.line_h + 2)
        self.row_gap = 6
        self.row_h = self.ctrl_h + self.row_gap
        self.col_gap = 8
        self.sep_gap = 8
        self.pad_right = 8
        self.label_px = 0
        self.y = top
        self.bottom = top
        self.overflow = []

    def font_at(self, size):
        size = int(size)
        found = self._fonts.get(size)
        if found is None:
            found = tk.font.Font(family=Theme.get_font_family(), size=size,
                                 weight='normal')
            self._fonts[size] = found
        return found

    def measure(self, text, font=None):
        return (font or self.font).measure(text)

    def fit_labels(self, texts):
        widest = 0
        for text in texts:
            width = self.font.measure(text + ' ')
            if width > widest:
                widest = width
        self.label_px = min(int(widest) + 12, int(self.width * 0.42))
        return self.label_px

    def col_x(self):
        return self.label_px + self.col_gap

    def avail(self):
        return self.width - self.col_x() - self.pad_right

    def take(self, rows=1):
        y = self.y
        self.y += self.row_h * rows
        if self.y > self.bottom:
            self.bottom = self.y
        return y

    def separator(self):
        y = self.y - self.row_gap + self.sep_gap
        self.y = y + 1 + self.sep_gap
        if self.y > self.bottom:
            self.bottom = self.y
        return y

    def fit_text(self, text, max_width):
        for size in (self.font.cget('size'), Theme.SIZE_SMALL, Theme.SIZE_TINY):
            font = self.font_at(size)
            if font.measure(text) <= max_width:
                return font, text
        font = self.font_at(Theme.SIZE_TINY)
        trimmed = text
        while trimmed and font.measure(trimmed + '…') > max_width:
            trimmed = trimmed[:-1]
        if trimmed:
            return font, trimmed + '…'
        return font, text[:1]

    def check(self, name, right_edge):
        if right_edge > self.width - 1:
            self.overflow.append((name, int(right_edge)))
        return right_edge


class Separator_x():
    def __init__(self, parent, x, y): 
        self.parent = parent
        self.x = x
        self.y = y
        self.parent.update()
        self.blank = tk.PhotoImage()
        self.sep = tk.Label(self.parent, bg='#090909', image=self.blank, compound='c', border=0, width=self.parent.winfo_width(), height=1)
        self.sep.place(x=self.x, y=self.y)
    
        
    def hide(self):
        self.sep.place_forget()

    def unhide(self):
        self.parent.update()
        self.sep.place(x=self.x, y=self.y)  
        self.sep.configure(width=self.parent.winfo_width())
   

class Separator_y():
    def __init__(self, parent, x, y): 
        self.parent = parent
        self.x = x
        self.y = y        
        self.parent.update()
        self.blank = tk.PhotoImage()
        self.sep = tk.Label(self.parent, bg='#090909', image=self.blank, compound='c', border=0, width=1, height=self.parent.winfo_height())
        self.sep.place(x=self.x, y=self.y) 
    
        
    def hide(self):
        self.sep.place_forget()

    def unhide(self):
        self.parent.update()
        self.sep.place(x=self.x, y=self.y)  
        self.sep.configure(height=self.parent.winfo_height())          

class Text():
    def __init__(self, parent, text, style_level, x, y, width, height):
        self.blank = tk.PhotoImage()
        
        if style_level == 1:
            self.style = style.text_1       
        elif style_level == 2:
            self.style = style.text_2
        elif style_level == 3:
            self.style = style.text_3
            
        self.label = tk.Label(parent, self.style, image=self.blank, compound='c', text=text, anchor='w', width=width, height=height)
        self.label.place(x=x, y=y)
    
    def configure(self, text):
        self.label.configure(text=text)

class Scrollbar_y():
    def __init__(self, parent, child): 

        self.child = child

        self.trough_short_dim = 15
        self.trough_long_dim = []
        self.handle_short_dim = self.trough_short_dim*0.5
        
        self.top_of_handle = []
        self.middle_of_handle = []
        self.bottom_of_handle = []
        
        self.old_coord = 0
                
        self.child.bind('<Configure>', self.resize_scrollbar)

        self.scrollbar_canvas = parent
        self.scrollbar_canvas.configure(width=self.trough_short_dim)
        self.scrollbar_canvas.bind("<MouseWheel>", self.scroll)
        self.scrollbar_canvas.bind("<ButtonPress-1>", self.scroll)
        self.scrollbar_canvas.bind("<B1-Motion>", self.scroll)     
        
        self.resize_scrollbar(None)

    def resize_scrollbar(self, event):
        self.child.update()
        self.child.configure(scrollregion=self.child.bbox("all"))
        
        self.trough_long_dim = self.child.winfo_height()
        self.scrollbar_canvas.delete('all')   
        self.scrollbar_canvas.configure(height=self.trough_long_dim)          
        
        x1 = (self.trough_short_dim-self.handle_short_dim)/2
        x2 = self.trough_short_dim-x1
        y1 = self.child.yview()[0]*self.trough_long_dim
        y2 = self.child.yview()[1]*self.trough_long_dim
  
        self.middle_of_handle = self.scrollbar_canvas.create_rectangle(x1, y1, x2, y2, fill='grey25', outline='')

    def scroll(self, event):
        delta = 0
    
        handle_y1 = self.scrollbar_canvas.coords(self.middle_of_handle)[1]
        handle_y2 = self.scrollbar_canvas.coords(self.middle_of_handle)[3]
        handle_center = (handle_y2-handle_y1)/2 + handle_y1

        if event.type == '38':
            delta = -int(event.delta/20.0)

        elif event.type == '4':
            if event.y > handle_y1 and event.y<handle_y2:
                self.old_coord = event.y
            else:
                self.old_coord = handle_center

            delta = event.y-self.old_coord
  
        elif event.type == '6':
            delta = event.y-self.old_coord
            
        if handle_y1+delta<0:
            delta = -handle_y1
        elif handle_y2+delta>self.trough_long_dim:
            delta = self.trough_long_dim-handle_y2

        self.scrollbar_canvas.move(self.middle_of_handle, 0, delta)

        handle_y1 = self.scrollbar_canvas.coords(self.middle_of_handle)[1]

        self.child.yview_moveto(handle_y1/self.trough_long_dim)
        
        self.old_coord = event.y
        
    def set(self, value):
        handle_y1 = self.scrollbar_canvas.coords(self.middle_of_handle)[1]
        handle_y2 = self.scrollbar_canvas.coords(self.middle_of_handle)[3]
        handle_center = (handle_y2-handle_y1)/2 + handle_y1
        
        coord_del = self.scrollbar_canvas.winfo_height()*value-handle_center
        self.old_coord = self.scrollbar_canvas.winfo_height()*value
        
        self.scrollbar_canvas.move(self.middle_of_handle, 0, coord_del)
  
    def hide(self):
        pass

    def unhide(self):
        pass   

class Timeline():
    def __init__(self, parent, widget, temp_toggle_swapper, add_action):  
        self.parent = parent
        self.add_action = add_action
        self.temp_toggle_swapper = temp_toggle_swapper

        self.frame_length = 0 
        self.height = 20
        self.counter_width = 40        

        self.entry_string = tk.StringVar()
        self.entry_string.set(0)

        self.last_position = 0
        
        self.max_ = 100

        self.handle = []
        self.slider_left = []
        self.slider_right = []
           
        self.parent.bind('<Configure>', self.window_resize)

        self.slider = tk.Canvas(self.parent, style.timeline_canvas, height=self.height)
        self.slider.place(x=0, y=0)
        self.slider.bind('<B1-Motion>', lambda e: self.update_timeline_handle(e, True))
        self.slider.bind('<ButtonPress-1>', lambda e: self.update_timeline_handle(e, True))
        self.slider.bind('<ButtonRelease-1>', lambda e: self.update_timeline_handle(e, True))
        self.slider.bind('<MouseWheel>', lambda e: self.update_timeline_handle(e, True))

        self.entry_width = 40
        self.entry = tk.Entry(self.parent, style.entry_3, textvariable=self.entry_string)
        self.entry.bind('<Return>', lambda event: self.entry_input(event))      

    def draw_timeline(self):
        self.slider.delete('all')
        
        self.slider.configure(width=self.frame_length)
        self.entry.place(x=self.parent.winfo_width()-self.counter_width, y=0)  

        slider_pad = 20
        entry_pad = 20
        self.slider_left = slider_pad
        self.slider_right = self.frame_length-entry_pad-self.entry_width 
        slider_center = (self.height)/2

        line_loc = self.pos2coord(self.last_position)

        line_height = 8
        line_width = 1.5
        line_x1 = line_loc-line_width
        line_y1 = slider_center -line_height
        line_x2 = line_loc+line_width
        line_y2 = slider_center +line_height        

        
        trough_x1 = self.slider_left
        trough_y1 = slider_center-1
        trough_x2 = self.slider_right
        trough_y2 = slider_center+1  

        self.slider.create_rectangle(trough_x1, trough_y1, trough_x2, trough_y2, fill='#43474D', outline='')        
        self.handle = self.slider.create_rectangle(line_x1, line_y1, line_x2, line_y2, fill='#FFFFFF', outline='')    

    def coord2pos(self, coord):
        return float(coord-self.slider_left)*self.max_/(self.slider_right-self.slider_left)
        
    def pos2coord(self, pos):
        return float(float(pos)*(self.slider_right-self.slider_left)/self.max_ + self.slider_left)
  

    def update_timeline_handle(self, event, also_update_entry=False):
        requested = True

        if isinstance(event, float):
            position = event
            requested = False
        else:
            if event.type == '38':
                position = self.last_position+int(event.delta/120.0)
                
            elif event.type == '4':
                x_coord = float(event.x)
                position = self.coord2pos(x_coord)
                
                self.temp_toggle_swapper('off')
                self.add_action("play_video", "stop")
                
            elif event.type == '5':
                x_coord = float(event.x)
                position = self.coord2pos(x_coord)       
                
                self.temp_toggle_swapper('on')

            elif event.type == '6':
                x_coord = float(event.x)
                position = self.coord2pos(x_coord)

        if position < 0: position = 0
        elif position > self.max_: position = self.max_

        position = round(position)    

        if position != self.last_position:
            self.slider.move(self.handle, self.pos2coord(position) - self.pos2coord(self.last_position), 0)
            
            if requested:
                self.add_action("get_requested_video_frame", position)          

            self.last_position = position
            
            if also_update_entry:
                self.entry_string.set(str(position))

    def entry_input(self, event): 
        self.entry.update()
        try:
            input_num = float(self.entry_string.get())
            self.update_timeline_handle(input_num, False)
        except:
            return
    
    def set(self, value):
        self.update_timeline_handle(float(value), also_update_entry=True)

    def get(self):
        return int(self.last_position)
        
        
    def set_length(self, value):
        self.max_ = value
        self.update_timeline_handle(float(self.last_position), also_update_entry=True)

    def get_length(self):
        return int(self.max_)
        
    def window_resize(self, event):
        self.parent.update()
        self.frame_length = self.parent.winfo_width()
        self.draw_timeline()
          


        
class Button():
    def __init__(self, parent, name, style_level, function, args, data_type, x, y, width=125, height=20):          
        self.default_data = DEFAULT_DATA
        self.name = name
        self.function = function
        self.args = args
        self.info = []
        self.state = []
        self.hold_state = []
        self.error = []
        self.data_type = data_type
        
        if style_level == 1:
            self.button_style = style.button_1        
        elif style_level == 2:
            self.button_style = style.button_2 
        elif style_level == 3:
            self.button_style = style.button_3


        if self.default_data[self.name+'Display'] == 'both':   
            img = Image.open(self.default_data[self.name+'IconOn'])
            resized_image= img.resize((20,20), Image.ANTIALIAS)
            self.icon_on = ImageTk.PhotoImage(resized_image)
            img = Image.open(self.default_data[self.name+'IconOff'])
            resized_image= img.resize((20,20), Image.ANTIALIAS)
            self.icon_off = ImageTk.PhotoImage(resized_image)
            img = Image.open(self.default_data[self.name+'IconHover'])
            resized_image= img.resize((20,20), Image.ANTIALIAS)
            self.icon_hover = ImageTk.PhotoImage(resized_image)
            
            text = ' '+self.default_data[self.name+'Text']
            
        elif self.default_data[self.name+'Display'] == 'icon':   
            img = Image.open(self.default_data[self.name+'IconOn'])
            resized_image= img.resize((20,20), Image.ANTIALIAS)
            self.icon_on = ImageTk.PhotoImage(resized_image)
            img = Image.open(self.default_data[self.name+'IconOff'])
            resized_image= img.resize((20,20), Image.ANTIALIAS)
            self.icon_off = ImageTk.PhotoImage(resized_image)
            img = Image.open(self.default_data[self.name+'IconHover'])
            resized_image= img.resize((20,20), Image.ANTIALIAS)
            self.icon_hover = ImageTk.PhotoImage(resized_image)            
            
            text = ''
            
        elif self.default_data[self.name+'Display'] == 'text':
            self.icon_on = tk.PhotoImage()
            self.icon_off = tk.PhotoImage()
            self.icon_hover = tk.PhotoImage()
            
            text = ' '+self.default_data[self.name+'Text']

        self.button = tk.Button(parent, self.button_style, compound='left', text=text, anchor='w')
        self.button.configure(width=width, height=height)
        self.button.place(x=x, y=y)   

        self.button.bind("<Enter>", lambda event: self.on_enter())
        self.button.bind("<Leave>", lambda event: self.on_leave())     
        
        if self.function != None:
            if self.args != None:
                self.button.configure(command=lambda: self.function(self.args))
            else:
                self.button.configure(command=lambda: self.function())
                
        self.button.configure(image=self.icon_on) 
        
        if self.default_data[self.name+'State']:
            self.enable_button()

        else:
            self.disable_button()
    
    def add_info_frame(self, info):
        self.info = info
        
    
    def on_enter(self):
        if self.info:
            self.info.configure(text=self.default_data[self.name+'InfoText'])
    
        if not self.state and not self.error:
            self.button.configure(image=self.icon_hover)    
            self.button.configure(fg='#B1B1B2') 

    def on_leave(self):
        if not self.state and not self.error:

            self.button.configure(image=self.icon_off)  
            self.button.configure(fg='#828282') 

    def enable_button(self):

        self.button.configure(image=self.icon_on)
        self.button.configure(fg='#FFFFFF') 
        self.state = True
        self.error = False
        
    def disable_button(self):

        self.button.configure(image=self.icon_off)
        self.button.configure(fg='#828282') 
        self.state = False
        self.error = False

    def toggle_button(self):
        self.state = not self.state
        
        if self.state:
            self.button.configure(image=self.icon_on)
            self.button.configure(fg='#FFFFFF') 
        else:
            self.button.configure(image=self.icon_off)
            self.button.configure(fg='#828282') 
       
    def temp_disable_button(self):
        self.hold_state = self.state
        self.state = False
        
    def temp_enable_button(self):
        self.state = self.hold_state

    def error_button(self):

        self.button.configure(image=self.icon_off)
        self.button.configure(fg='light goldenrod') 
        self.state = False 
        self.error = True
        
    def get(self):
        return self.state
        
    def set(self, value, request_frame=True):
        if value:
            self.enable_button()

        elif not value:
            self.disable_button()
        if request_frame:
            if self.function != None:
                if self.args != None:
                    self.function(self.args)
                else:
                    self.function()            
       
    def hide(self):
        pass
        
    def unhide(self):
        pass

    def get_data_type(self):
        return self.data_type
        
    def load_default(self):
        self.set(self.default_data[self.name+'State'])  

class TextSelection():
    def __init__(self, parent, name, display_text, style_level, function, argument, data_type, width, height, x, y, text_percent, layout=None):
        self.blank = tk.PhotoImage()

        self.default_data = DEFAULT_DATA
        self.parent = parent
        self.name = name
        self.function = function
        self.argument = argument
        self.data_type = data_type
        self.style = []
        self.info = []

        if style_level == 3:
            self.frame_style = style.canvas_frame_label_3 
            self.text_style = style.text_3
            self.sel_off_style = style.text_selection_off_3
            self.sel_on_style = style.text_selection_on_3
            self.segment_off_style = style.segment_off_3
            self.segment_on_style = style.segment_on_3
        
        if style_level == 2:
            self.frame_style = style.canvas_frame_label_2
            self.text_style = style.text_2
            self.sel_off_style = style.text_selection_off_2
            self.sel_on_style = style.text_selection_on_2
            self.segment_off_style = style.text_selection_off_2
            self.segment_on_style = style.text_selection_on_2

        self.segmented = layout is not None and style_level == 3

        if self.segmented:
            self.width = layout.width
            self.height = layout.ctrl_h
            self.text_width = layout.label_px
            x = 0
            y = layout.take()
        else:
            self.width = width
            self.height = height
            self.text_width = int(width*(1.0-text_percent))

        self.display_text = display_text+' '
        
        self.textselect_label = {}
        
        self.selection = self.default_data[self.name+'Mode']
        
        self.ts_frame = tk.Frame(self.parent, self.frame_style, width=self.width, height=self.height)
        self.ts_frame.place(x=x, y=y)
        self.ts_frame.bind("<Enter>", lambda event: self.on_enter())

        label_options = {}
        if self.segmented:
            label_options['font'] = layout.font
        
        self.text_label = tk.Label(self.ts_frame, self.text_style, image=self.blank, compound='c', text=self.display_text, anchor='e', width=self.text_width, height=self.height, **label_options)
        self.text_label.place(x=0, y=0)

        if self.segmented:
            self._build_segments(layout)
            return
        
        self.font = tk.font.Font(family=Theme.get_font_family(), size=Theme.SIZE_NORMAL, weight="normal")
        x_spacing = self.text_width + 10

        
        for mode in self.default_data[self.name+'Modes']:
            shown = mode_display(mode)
            m_len = self.font.measure(shown)

            self.textselect_label[mode] = tk.Label(self.ts_frame, self.sel_off_style, text=shown, image=self.blank, compound='c', anchor='c', width=m_len, height=height)
            self.textselect_label[mode].place(x=x_spacing, y=0)
            self.textselect_label[mode].bind("<ButtonRelease-1>", lambda event, mode=mode: self.select_ui_text_selection(mode))
            
            if mode==self.selection:
                self.textselect_label[mode].configure(self.sel_on_style)
            
            x_spacing = x_spacing + m_len+10

    def _build_segments(self, layout):
        modes = list(self.default_data[self.name+'Modes'])
        texts = [mode_display(mode) for mode in modes]
        gap = 2
        avail = layout.avail()
        count = len(texts)
        sizes = (layout.font.cget('size'), Theme.SIZE_SMALL, Theme.SIZE_TINY)

        font = layout.font
        base = [layout.measure(text) + 10 for text in texts]
        for size in sizes:
            candidate = layout.font_at(size)
            widths_needed = [candidate.measure(text) + 10 for text in texts]
            if sum(widths_needed) + gap * (count - 1) <= avail:
                font = candidate
                base = widths_needed
                break
        else:
            font = layout.font_at(Theme.SIZE_TINY)
            base = [font.measure(text) + 10 for text in texts]

        needed = sum(base) + gap * (count - 1)
        if needed <= avail:
            extra = (avail - needed) / float(count)
            widths = [int(width + extra) for width in base]
        else:
            cell = max(24, int((avail - gap * (count - 1)) / count))
            widths = [cell for _ in texts]

        widths[-1] += avail - (sum(widths) + gap * (count - 1))
        x = layout.col_x()

        for index, mode in enumerate(modes):
            shown = texts[index]
            cell_font = font
            if cell_font.measure(shown) > widths[index] - 8:
                cell_font, shown = layout.fit_text(shown, widths[index] - 8)
            label = tk.Label(self.ts_frame, self.segment_off_style, text=shown,
                             image=self.blank, compound='c', anchor='c',
                             width=widths[index], height=self.height - 2,
                             font=cell_font, cursor='hand2')
            label.place(x=x, y=1)
            label.bind("<ButtonRelease-1>",
                       lambda event, mode=mode: self.select_ui_text_selection(mode))
            label.bind("<Enter>", lambda event: self.on_enter())
            self.textselect_label[mode] = label
            if mode == self.selection:
                label.configure(self.segment_on_style)
            x += widths[index] + gap

        layout.check(self.name, x - gap)

    def select_ui_text_selection(self, selection, request_frame=True):
        if selection not in self.textselect_label:
            return

        on_style = self.segment_on_style if self.segmented else self.sel_on_style
        off_style = self.segment_off_style if self.segmented else self.sel_off_style

        for mode, label in self.textselect_label.items():
            label.configure(on_style if mode == selection else off_style)

        self.selection = selection
        if request_frame:
            self.function(self.argument, self.name)

    def add_info_frame(self, info):
        self.info = info 
        
    def on_enter(self):
        if self.info:
            self.info.configure(text=self.default_data[self.name+'InfoText'])
 
    def get(self):
        return self.selection
    
    def set(self, value, request_frame=True):
        self.select_ui_text_selection(value, request_frame)
        
    def hide(self):
        pass
        
    def unhide(self):
        pass 
        
    def get_data_type(self):
        return self.data_type  

    def load_default(self):
        self.set(self.default_data[self.name+'Mode'])           
 

class Switch2():
    def __init__(self, parent, name, display_text, style_level, function, argument, width, height, x, y, layout=None):
        self.blank = tk.PhotoImage()
        self.default_data = DEFAULT_DATA
        self.parent = parent
        self.name = name
        self.function = function
        self.argument = argument
        self.data_type = argument
        self.width = width
        self.height = height
        self.x = x
        self.y = y
        self.style = []
        self.info = []
        
        self.state = self.default_data[name+'State']
        
        if style_level == 3:
            self.frame_style = style.canvas_frame_label_3 
            self.text_style = style.text_3
            self.entry_style = style.entry_3 
      
        self.display_text = display_text

        if layout is not None:
            self.width = layout.width
            self.height = layout.ctrl_h
            self.x = 0
            self.y = layout.take()
            icon_h = max(14, self.height - 4)
        else:
            icon_h = 40

        self.icon_off = _scaled_icon(style.icon['IconOff'], icon_h)
        self.icon_on = _scaled_icon(style.icon['IconOn'], icon_h)
        icon_w = self.icon_off.width()

        self.switch_frame = tk.Frame(self.parent, self.frame_style, width=self.width, height=self.height)
        self.switch_frame.place(x=self.x, y=self.y)
        self.switch_frame.bind("<Enter>", lambda event: self.on_enter())
 
        self.switch = tk.Label(self.switch_frame, style.parameter_switch_3, image=self.icon_off, width=icon_w, height=icon_h)
        if self.state:
            self.switch.configure(image=self.icon_on)
        self.switch.place(x=0, y=max(0, (self.height - icon_h) // 2))
        self.switch.bind("<ButtonRelease-1>", lambda event: self.toggle_switch(event))
        
        text_x = icon_w + 10
        if layout is not None:
            text_width = max(24, self.width - text_x - layout.pad_right)
            text_options = {'font': layout.font}
        else:
            text_width = self.width - text_x
            text_options = {}

        self.switch_text = tk.Label(self.switch_frame, style.parameter_switch_3, image=self.blank, compound='right', text=self.display_text, anchor='w', width=text_width, height=self.height, **text_options)
        self.switch_text.place(x=text_x, y=0)

        if layout is not None:
            layout.check(self.name, text_x + text_width)

    def toggle_switch(self, event, set_value=None, request_frame=True):
        if set_value==None:
            self.state = not self.state
        else:
            self.state = set_value
            
        if self.state:
            self.switch.configure(image=self.icon_on)
            
        else:
            self.switch.configure(image=self.icon_off)

        if request_frame:
            self.function(self.argument, self.name, use_markers=False)
    
    def add_info_frame(self, info):
        self.info = info
        
    def on_enter(self):
        if self.info:
            self.info.configure(text=self.default_data[self.name+'InfoText'])
     
    
    def hide(self):
        self.switch_frame.place_forget()
        self.switch.place_forget()
        self.switch_text.place_forget()
        
    def unhide(self):
        self.switch_frame.place(x=self.x, y=self.y)    
        self.switch.place(x=0, y=2)
        self.switch_text.place(x=50, y=0)
        
    def set(self, value, request_frame=True):
        self.toggle_switch(None, value, request_frame)

    def get(self):
        return self.state   

    def get_data_type(self):
        return self.data_type 

    def load_default(self):
        self.set(self.default_data[self.name+'State'])        
                
class Slider2():
    def __init__(self, parent, name, display_text, style_level, function, argument, width, height, x, y, slider_percent, layout=None):

        self.default_data = DEFAULT_DATA
        self.blank = tk.PhotoImage() 
        
        self.parent = parent
        self.name = name
        self.function = function
        self.data_type = argument
        self.x = x
        self.y = y
        self.slider_percent = slider_percent
        self.width = width
        self.height = height
        self.info = []
        
        self.amount = self.default_data[name+'Amount']
        
        if style_level == 1:
            self.frame_style = style.canvas_frame_label_1 
            self.text_style = style.text_1
            self.entry_style = style.entry_3          

        elif style_level == 3:
            self.frame_style = style.canvas_frame_label_3 
            self.text_style = style.text_3
            self.entry_style = style.entry_3    
        
        self.entry_string = tk.StringVar()
        self.entry_string.set(self.amount)        
        
        self.min_ = self.default_data[name+'Min']
        self.max_ = self.default_data[name+'Max'] 
        self.inc_ = self.default_data[name+'Inc']

        if layout is not None:
            width = layout.width
            height = layout.ctrl_h
            x = 0
            y = layout.take()
            self.width = width
            self.height = height
            self.x = x
            self.y = y   
        self.display_text = display_text+' '         

        
        self.frame_x = x
        self.frame_y = y
        self.frame_width = width
        self.frame_height = height
    
        self.frame = tk.Frame(self.parent, self.frame_style, width=self.frame_width, height=self.frame_height)
        self.frame.place(x=self.frame_x, y=self.frame_y)
        self.frame.bind("<Enter>", lambda event: self.on_enter())


        self.txt_label_x = 0
        self.txt_label_y = 0
        self.txt_label_width = int(width*(1.0-slider_percent)) if layout is None else layout.label_px        

        self.label = tk.Label(self.frame, self.text_style, image=self.blank, compound='c', text=self.display_text, anchor='e', width=self.txt_label_width, height=self.height)
        self.label.place(x=self.txt_label_x, y=self.txt_label_y)
        
        self.slider_canvas_x = self.txt_label_width
        self.slider_canvas_y = 0
        self.slider_canvas_width = width-self.txt_label_width
        
        self.slider = tk.Canvas(self.frame, self.frame_style, width=self.slider_canvas_width, height=self.height)
        self.slider.place(x=self.slider_canvas_x, y=self.slider_canvas_y)
        self.slider.bind('<B1-Motion>', lambda e: self.update_handle(e, True))
        self.slider.bind('<MouseWheel>', lambda e: self.update_handle(e, True))         

        self.entry_width = 60
        self.entry_x = self.frame_width-self.entry_width 
        self.entry_y = 0

        self.entry = tk.Entry(self.frame, self.entry_style, textvariable=self.entry_string)
        self.entry.place(x=self.entry_x, y=self.entry_y)
        self.entry.bind('<Return>', lambda event: self.entry_input(event))      

        self.slider_pad = 20
        self.entry_pad = 20

        if layout is not None:
            self.slider_canvas_x = layout.col_x()
            self.slider_canvas_width = self.entry_x - 10 - self.slider_canvas_x
            self.slider.place(x=self.slider_canvas_x, y=0, width=self.slider_canvas_width, height=self.height)
            self.entry_x = self.width - self.entry_width - 2
            entry_h = layout.line_h + 4
            self.entry.place(x=self.entry_x, y=max(0, (self.height - entry_h) // 2), width=self.entry_width, height=entry_h)
            self.label.place(x=self.txt_label_x, y=self.txt_label_y, width=self.txt_label_width, height=self.height)
            self.slider_left = 4
            self.slider_right = self.slider_canvas_width - 4
            layout.check(self.name, self.entry_x + self.entry_width)
        else:
            self.slider_left = self.slider_pad
            self.slider_right = self.slider_canvas_width-self.entry_pad-self.entry_width

        self.slider_center = (self.height+1)/2

        self.oval_loc = self.pos2coord(self.amount)
        self.oval_radius = 5
        self.oval_x1 = self.oval_loc-self.oval_radius
        self.oval_y1 = self.slider_center-self.oval_radius
        self.oval_x2 = self.oval_loc+self.oval_radius
        self.oval_y2 = self.slider_center+self.oval_radius
        
        self.trough_x1 = self.slider_left
        self.trough_y1 = self.slider_center-2
        self.trough_x2 = self.slider_right
        self.trough_y2 = self.slider_center+2  

        self.slider.create_rectangle(self.trough_x1, self.trough_y1, self.trough_x2, self.trough_y2, fill='#1F1F1F', outline='')        
        self.handle = self.slider.create_oval(self.oval_x1, self.oval_y1, self.oval_x2, self.oval_y2, fill='#919191', outline='')
        
    def coord2pos(self, coord):
        return float((coord-self.slider_left)*(self.max_-self.min_)/(self.slider_right-self.slider_left) + self.min_)
        
    def pos2coord(self, pos):
        return float((float(pos)-self.min_)*(self.slider_right-self.slider_left)/(self.max_-self.min_) + self.slider_left)

    def update_handle(self, event, also_update_entry=False, request_frame=True):
        if isinstance(event, float):
            position = event

        elif event.type == '38':
            position = self.amount+self.inc_*int(event.delta/120.0)

        elif event.type == '6':
            x_coord = float(event.x)
            position = self.coord2pos(x_coord)
            
        if position < self.min_: position = self.min_
        elif position > self.max_: position = self.max_
        
        position_inc = round((position-self.min_) / self.inc_)      
        position = (position_inc * self.inc_)+self.min_

        if position != self.amount:
            self.slider.move(self.handle, self.pos2coord(position) - self.pos2coord(self.amount), 0)

            self.amount = position
            
            if also_update_entry:
                self.entry_string.set(str(position))
            
            if request_frame:
                self.function(self.data_type, self.name, use_markers=False)
                
    
    def add_info_frame(self, info):
        self.info = info
    
    def on_enter(self):
        if self.info:
            self.info.configure(text=self.default_data[self.name+'InfoText'])
        
    def entry_input(self, event): 
        self.entry.update()
        try:
            input_num = float(self.entry_string.get())
            self.update_handle(input_num, False)
        except:
            return
    
    def set(self, value, request_frame=True):
        self.update_handle(float(value), True)

    def get(self):
        return self.amount
        
    def hide(self):
        self.frame.place_forget()
        self.label.place_forget()
        self.slider.place_forget()
        self.entry.place_forget()
        
    def unhide(self):
        self.frame.place(x=self.frame_x, y=self.frame_y)    
        self.label.place(x=self.txt_label_x, y=self.txt_label_y)
        self.slider.place(x=self.slider_canvas_x, y=self.slider_canvas_y)    
        self.entry.place(x=self.entry_x, y=self.entry_y)  
            
            
    def get_data_type(self):
        return self.data_type 

    def load_default(self):
        self.set(self.default_data[self.name+'Amount'])


class Slider3():
    def __init__(self, parent, name, display_text, style_level, function, argument, width, height, x, y, slider_percent):

        self.blank = tk.PhotoImage()

        self.parent = parent
        self.name = name
        self.function = function
        self.data_type = argument
        self.x = x
        self.y = y
        self.slider_percent = slider_percent
        self.width = width
        self.height = height
        self.info = []

        self.amount = 0

        if style_level == 1:
            self.frame_style = style.canvas_frame_label_1
            self.text_style = style.text_1
            self.entry_style = style.entry_3

        elif style_level == 3:
            self.frame_style = style.canvas_frame_label_3
            self.text_style = style.text_3
            self.entry_style = style.entry_3

        self.entry_string = tk.StringVar()
        self.entry_string.set(self.amount)

        self.min_ = -2
        self.max_ = 2
        self.inc_ = 0.001
        self.display_text = display_text + ' '


        self.frame_x = x
        self.frame_y = y
        self.frame_width = width
        self.frame_height = height

        self.frame = tk.Frame(self.parent, self.frame_style, width=self.frame_width, height=self.frame_height)
        self.frame.place(x=self.frame_x, y=self.frame_y)


        self.txt_label_x = 0
        self.txt_label_y = 0
        self.txt_label_width = int(width * (1.0 - slider_percent))

        self.label = tk.Label(self.frame, self.text_style, image=self.blank, compound='c', text=self.display_text, anchor='e', width=self.txt_label_width, height=self.height)
        self.label.place(x=self.txt_label_x, y=self.txt_label_y)

        self.slider_canvas_x = self.txt_label_width
        self.slider_canvas_y = 0
        self.slider_canvas_width = width - self.txt_label_width

        self.slider = tk.Canvas(self.frame, self.frame_style, width=self.slider_canvas_width, height=self.height)
        self.slider.place(x=self.slider_canvas_x, y=self.slider_canvas_y)
        self.slider.bind('<B1-Motion>', lambda e: self.update_handle(e, True))
        self.slider.bind('<MouseWheel>', lambda e: self.update_handle(e, True))

        self.entry_width = 60
        self.entry_x = self.frame_width - self.entry_width
        self.entry_y = 0

        self.entry = tk.Entry(self.frame, self.entry_style, textvariable=self.entry_string)
        self.entry.place(x=self.entry_x, y=self.entry_y)
        self.entry.bind('<Return>', lambda event: self.entry_input(event))

        self.slider_pad = 20
        self.entry_pad = 20
        self.slider_left = self.slider_pad
        self.slider_right = self.slider_canvas_width - self.entry_pad - self.entry_width
        self.slider_center = (self.height + 1) / 2

        self.oval_loc = self.pos2coord(self.amount)
        self.oval_radius = 5
        self.oval_x1 = self.oval_loc - self.oval_radius
        self.oval_y1 = self.slider_center - self.oval_radius
        self.oval_x2 = self.oval_loc + self.oval_radius
        self.oval_y2 = self.slider_center + self.oval_radius

        self.trough_x1 = self.slider_left
        self.trough_y1 = self.slider_center - 2
        self.trough_x2 = self.slider_right
        self.trough_y2 = self.slider_center + 2

        self.slider.create_rectangle(self.trough_x1, self.trough_y1, self.trough_x2, self.trough_y2, fill='#1F1F1F', outline='')
        self.handle = self.slider.create_oval(self.oval_x1, self.oval_y1, self.oval_x2, self.oval_y2, fill='#919191', outline='')

    def coord2pos(self, coord):
        return float((coord - self.slider_left) * (self.max_ - self.min_) / (self.slider_right - self.slider_left) + self.min_)

    def pos2coord(self, pos):
        return float((float(pos) - self.min_) * (self.slider_right - self.slider_left) / (self.max_ - self.min_) + self.slider_left)

    def update_handle(self, event, also_update_entry=False, request_frame=True):
        if isinstance(event, float):
            position = event

        elif event.type == '38':
            position = self.amount + self.inc_ * int(event.delta / 120.0)

        elif event.type == '6':
            x_coord = float(event.x)
            position = self.coord2pos(x_coord)

        if position < self.min_:
            position = self.min_
        elif position > self.max_:
            position = self.max_

        position_inc = round((position - self.min_) / self.inc_)
        position = (position_inc * self.inc_) + self.min_

        if position != self.amount:
            self.slider.move(self.handle, self.pos2coord(position) - self.pos2coord(self.amount), 0)

            self.amount = position

            if also_update_entry:
                self.entry_string.set(str(position))

            if request_frame:
                self.function(self.data_type)


    def add_info_frame(self, info):
        self.info = info


    def entry_input(self, event):
        self.entry.update()
        try:
            input_num = float(self.entry_string.get())
            self.update_handle(input_num, False)
        except:
            return

    def set(self, value, request_frame=True):
        self.update_handle(float(value), True, request_frame)

    def get(self):
        return self.amount

    def hide(self):
        self.frame.place_forget()
        self.label.place_forget()
        self.slider.place_forget()
        self.entry.place_forget()

    def unhide(self):
        self.frame.place(x=self.frame_x, y=self.frame_y)
        self.label.place(x=self.txt_label_x, y=self.txt_label_y)
        self.slider.place(x=self.slider_canvas_x, y=self.slider_canvas_y)
        self.entry.place(x=self.entry_x, y=self.entry_y)


    def get_data_type(self):
        return self.data_type

    def load_default(self):
        self.set(0)

class Text_Entry():
    def __init__(self, parent, name, display_text, style_level, function, data_type, width, height, x, y, text_percent, layout=None):
        self.blank = tk.PhotoImage()

        self.default_data = DEFAULT_DATA
        self.parent = parent
        self.name = name
        self.function = function
        self.data_type = data_type
        self.width = width
        self.height = height
        self.style = []
        self.info = []

        if style_level == 3:
            self.frame_style = style.canvas_frame_label_3 
            self.text_style = style.text_3
            self.sel_off_style = style.text_selection_off_3
            self.sel_on_style = style.text_selection_on_3
        
        if style_level == 2:
            self.frame_style = style.canvas_frame_label_2
            self.text_style = style.text_2
            self.sel_off_style = style.text_selection_off_2
            self.sel_on_style = style.text_selection_on_2
        
        self.display_text = display_text+' '

        if layout is not None:
            self.width = layout.width
            self.height = layout.ctrl_h
            x = 0
            y = layout.take()
     
        self.entry_text = tk.StringVar()
        self.entry_text.set(self.default_data[self.name])
        
        self.ts_frame = tk.Frame(self.parent, self.frame_style, width=self.width, height=self.height)
        self.ts_frame.place(x=x, y=y)
        self.ts_frame.bind("<Enter>", lambda event: self.on_enter())
        
        if layout is not None:
            self.text_width = layout.label_px
            entry_x = layout.col_x()
            entry_width = layout.avail()
            entry_h = layout.line_h + 4
            entry_y = max(0, (self.height - entry_h) // 2)
        else:
            self.text_width = int(width*(1.0-text_percent))
            entry_x = self.text_width + 20
            entry_width = self.width - self.text_width - 50
            entry_h = 15
            entry_y = 0
        
        self.text_label = tk.Label(self.ts_frame, self.text_style, image=self.blank, compound='c', text=self.display_text, anchor='e', width=self.text_width, height=self.height)
        self.text_label.place(x=0, y=0)
        
        
        
        self.entry = tk.Entry(self.ts_frame, style.entry_2, textvariable=self.entry_text)
        self.entry.place(x=entry_x, y=entry_y, width=entry_width, height=entry_h)
        self.entry.bind("<Return>", lambda event: self.send_text(self.entry_text.get())) 

        if layout is not None:
            layout.check(self.name, entry_x + entry_width)
        
    def send_text(self, text):
        self.function(self.data_type, self.name, use_markers=False)

    def add_info_frame(self, info):
        self.info = info 
        
    def on_enter(self):
        if self.info:
            self.info.configure(text=self.default_data[self.name+'InfoText'])
 
    def get(self):
        return self.entry_text.get()
    
    def set(self, value, request_frame=True):
        pass
        
    def hide(self):
        pass
        
    def unhide(self):
        pass 
        
    def get_data_type(self):
        return self.data_type  

    def load_default(self):
        pass
        
class VRAM_Indicator():
    def __init__(self, parent, style_level, width, height, x, y):
        self.parent = parent
        self.width = width
        self.height = height
        self.x = x
        self.y = y
        self.blank = tk.PhotoImage()
        
        self.used = 0
        self.total = 1
        
        if style_level == 3:
            self.frame_style = style.canvas_frame_label_3 
            self.text_style = style.text_3
            self.sel_off_style = style.text_selection_off_3
            self.sel_on_style = style.text_selection_on_3
        
        if style_level == 2:
            self.frame_style = style.canvas_frame_label_2
            self.text_style = style.text_2
            self.sel_off_style = style.text_selection_off_2
            self.sel_on_style = style.text_selection_on_2
        
        if style_level == 1:
            self.frame_style = style.canvas_frame_label_1

        self.frame = tk.Frame(self.parent, self.frame_style, width=self.width, height=self.height)
        self.frame.place(x=self.x, y=self.y)
        
        self.label_name = tk.Label(self.frame, self.frame_style, image=self.blank, compound='c', fg='#b1b1b2', font=Theme.font(9), width=50, text='VRAM', height=self.height)
        self.label_name.place(x=0, y=0)

        
        
        
        self.canvas = tk.Canvas(self.frame, self.frame_style, highlightthickness =2, highlightbackground='#b1b1b2', width=self.width-60, height=self.height-4)
        self.canvas.place(x=50, y=0)
        
    def update_display(self):
        self.canvas.delete('all')
        width = self.canvas.winfo_width()

        try:
            ratio = self.used/self.total
        except ZeroDivisionError:
            ratio = 1
        
        if ratio>0.9:
            color = '#d10303'
        else:
            color = '#b1b1b2'
        width = ratio*width
        
        self.canvas.create_rectangle(0, 0, width, self.height, fill=color)
        
    
    def set(self, used, total):
        self.used = used
        self.total = total
        
        self.update_display()
        
    def hide(self):
        pass
 
    def unhide(self):
        pass  
        
class ModelCombo():

    ROW_H = 20
    MAX_ROWS = 2
    GAP = 6
    PAD = 6
    MARGIN = 6

    def __init__(self, parent, name, display_text, style_level, function,
                 argument, data_type, width, height, x, y, text_percent, layout=None):
        self.parent = parent
        self.name = name
        self.function = function
        self.argument = argument
        self.data_type = data_type
        self.default_data = DEFAULT_DATA
        self.info = None
        self.width = width
        self.display_text = display_text
        self._pos = (x, y)
        self.blank = tk.PhotoImage()

        self.modes = list(self.default_data[self.name + 'Modes'])
        if self.name == 'SwapperModelSel':
            try:
                from rope import Compat
                available = Compat.available_swappers()
                if available:
                    self.modes = [m for m in self.modes if m in available]
                order = {k: i for i, k in enumerate(Compat.SWAPPER_ORDER)}
                self.modes.sort(key=lambda m: order.get(m, 999))
            except Exception:
                pass

        self.selection = self.default_data[self.name + 'Mode']
        if self.selection not in self.modes and self.modes:
            self.selection = self.modes[0]

        self.textselect_label = {}

        font = rows = label_px = None
        if layout is not None:
            self.width = layout.width
            self.ROW_H = layout.ctrl_h
            self.GAP = 6
            self.PAD = 4
            self.MARGIN = layout.pad_right
            font = layout.font
            label_px = layout.label_px
            self.max_rows = 3
            rows = self._pack(font, label_px, layout.avail())[1]
            for size in (Theme.SIZE_SMALL, Theme.SIZE_TINY):
                if len(rows) <= self.max_rows:
                    break
                candidate = layout.font_at(size)
                candidate_rows = self._pack(candidate, label_px, layout.avail())[1]
                if len(candidate_rows) < len(rows):
                    font, rows = candidate, candidate_rows
        else:
            self.max_rows = self.MAX_ROWS
            for size in (Theme.SIZE_NORMAL, Theme.SIZE_SMALL, Theme.SIZE_TINY):
                f = tk.font.Font(family=Theme.get_font_family(), size=size,
                                 weight="normal")
                lp, rs = self._pack(f)
                font, rows, label_px = f, rs, lp
                if len(rs) <= self.MAX_ROWS:
                    break

        if layout is not None:
            x = 0
            y = layout.take(len(rows))

        self.frame = tk.Frame(parent, style.canvas_frame_label_3,
                              width=self.width, height=self.ROW_H * len(rows))
        self.frame.place(x=x, y=y)
        self.frame.bind("<Enter>", lambda e: self.on_enter())

        self._font = font
        self.rows = rows
        self.label_px = label_px

        total_h = self.ROW_H * len(rows)
        self.label = tk.Label(self.frame, style.text_3, text=self.display_text,
                              image=self.blank, compound='c', anchor='e',
                              width=label_px, height=self.ROW_H, font=font)
        self.label.place(x=0, y=max(0, (total_h - self.ROW_H) // 2))

        start_x = label_px + self.GAP
        right_edge = start_x
        for r, items in enumerate(rows):
            cx = start_x
            for mode, text, w in items:
                lbl = tk.Label(self.frame, style.text_selection_off_3, text=text,
                               image=self.blank, compound='c', anchor='c',
                               width=w, height=self.ROW_H, font=font,
                               cursor='hand2')
                lbl.place(x=cx, y=r * self.ROW_H)
                lbl.bind("<ButtonRelease-1>",
                         lambda e, m=mode: self.select_ui_text_selection(m))
                self.textselect_label[mode] = lbl
                cx += w + self.GAP
            if cx - self.GAP > right_edge:
                right_edge = cx - self.GAP

        if layout is not None:
            layout.check(self.name, right_edge)

        if self.selection in self.textselect_label:
            on_style = dict(style.text_selection_on_3)
            on_style.pop('font', None)
            self.textselect_label[self.selection].configure(on_style)

    def _pack(self, font, label_px=None, avail=None):
        if label_px is None:
            label_px = font.measure(self.display_text) + 10
        if avail is None:
            avail = self.width - (label_px + self.GAP) - self.MARGIN
        rows, cur, cx = [], [], 0
        for mode in self.modes:
            text = self._display(mode)
            w = font.measure(text) + self.PAD
            if cur and cx + w > avail:
                rows.append(cur)
                cur, cx = [], 0
            cur.append((mode, text, w))
            cx += w + self.GAP
        if cur:
            rows.append(cur)
        return label_px, rows

    def _display(self, mode):
        if self.name == 'SwapperModelSel':
            try:
                from rope import Compat
                return Compat.get_swapper_short_name(mode)
            except Exception:
                pass
        return mode_display(mode)

    def select_ui_text_selection(self, selection, request_frame=True):
        if selection not in self.textselect_label:
            return
        for mode, lbl in self.textselect_label.items():
            lbl.configure(style.text_selection_on_3 if mode == selection
                          else style.text_selection_off_3)
        self.selection = selection
        self._refresh_info()
        if request_frame:
            self.function(self.argument, self.name)

    def _info_text(self):
        text = self.default_data[self.name + 'InfoText']
        if self.name == 'SwapperModelSel':
            try:
                from rope import Compat
                desc = Compat.get_swapper_description(self.selection)
                if desc:
                    text = text + '\n当前：' + desc
            except Exception:
                pass
        return text

    def _refresh_info(self):
        info = getattr(self, 'info', None)
        if info is None:
            return
        try:
            info.configure(text=self._info_text())
        except Exception:
            pass

    def on_enter(self):
        self._refresh_info()

    def get(self):
        return self.selection

    def set(self, value, request_frame=True):
        if value in self.textselect_label:
            self.select_ui_text_selection(value, request_frame)
        elif request_frame:
            self.function(self.argument, self.name)

    def add_info_frame(self, info):
        self.info = info

    def get_data_type(self):
        return self.data_type

    def load_default(self):
        self.select_ui_text_selection(self.default_data[self.name + 'Mode'],
                                      request_frame=False)

    def hide(self):
        try:
            self._pos = (self.frame.winfo_x(), self.frame.winfo_y())
        except Exception:
            pass
        self.frame.place_forget()

    def unhide(self):
        self.frame.place(x=self._pos[0], y=self._pos[1])
