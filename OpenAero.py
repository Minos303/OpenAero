#git add .
#git commit -m "Designed a very basic and messy Aero Sim"
#git push origin main
#cd OpenAero
#Linux Run: python OpenAero.py
import math
import time
import threading
import dearpygui.dearpygui as dpg
class AeroSimulatorApp:
    ENV_PARAMS = {
        "Rho": 1.225,
        "Base_Velocity": 15.0,
        "Object_CD": 0.47
    }
    SPEEDS = [0.05, 0.1, 0.15, 0.2, 0.4, 0.8, 1.0, 2.0]
    def __init__(self):
        self.w, self.h = 1000, 600
        self.obj_x, self.obj_y = 500, 300
        self.obj_radius = 80
        self.particles = []
        self.t_data = []
        self.drag_data = []
        self.vel_data = []
        self.max_history = 200
        self.elapsed = 0.0
        self.speed_idx = 6
        self.paused = False
        self.notice = "Simulation initialized"
    def run(self):
        dpg.create_context()
        dpg.create_viewport(title='OpenAero Config', width=1200, height=900)
        dpg.setup_dearpygui()
        self.build_ui()
        dpg.show_viewport()
        dpg.set_global_font_scale(1.2)
        dpg.maximize_viewport()
        dpg.start_dearpygui()
        dpg.destroy_context()
    def build_ui(self):
        pt_id = 0
        for y in range(0, self.h, 20):
            for _ in range(4):
                self.particles.append({
                    'x': 0.0 - (pt_id * 2),
                    'y': float(y), 
                    'start_y': float(y), 
                    'tag': f"particle_{pt_id}"
                })
                pt_id += 1
        with dpg.window(tag="main_window"):
            with dpg.group(tag="setup_layer", show=False):
                dpg.add_text("Upload 3D Mesh (.obj):")
                dpg.add_spacer(height=10)
                dpg.add_button(label="Load Mesh Data", width=350, height=60)
            with dpg.group(tag="telemetry_layer"):
                with dpg.child_window(height=120, border=True):
                    with dpg.group(horizontal=True):
                        dpg.add_spacer(width=10)
                        with dpg.group():
                            dpg.add_text("Aero Profile: Test Cylinder", color=[255, 255, 255, 255])
                            dpg.add_text(f"Air Density: {self.ENV_PARAMS['Rho']} kg/m^3", color=[255, 255, 255, 255])
                            dpg.add_text(f"Drag Coeff (CD): {self.ENV_PARAMS['Object_CD']}", tag="ui_cd_value")
                        dpg.add_spacer(width=200)
                        with dpg.group():
                            dpg.add_text("Latest Notice: Running...", tag="message_text_tag", wrap=400, color=[255, 30, 0, 255])
                            dpg.add_text("Est. Drag Force: 0.00 N", tag="drag_text_tag", color=[0, 255, 0, 255])
                dpg.add_spacer(height=20)
                with dpg.child_window(height=80, border=True):
                    dpg.add_spacer(height=15)
                    with dpg.group(horizontal=True):
                        dpg.add_spacer(width=10)
                        dpg.add_button(label="Pause", callback=self.pause_playback, width=100, height=35)
                        dpg.add_button(label="Resume", callback=self.resume_playback, width=100, height=35)
                        dpg.add_button(label="Exit", callback=lambda: dpg.stop_dearpygui(), width=100, height=35)
                        dpg.add_spacer(width=20)
                        dpg.add_button(label="<<", callback=self.decrease_speed, width=60, height=35)
                        dpg.add_button(label=">>", callback=self.increase_speed, width=60, height=35)
                        dpg.add_spacer(width=10)
                        dpg.add_text("Sim Speed: 1.0x", tag="speed_indicator_tag", color=[255, 255, 255, 255])
                dpg.add_spacer(height=20)
                with dpg.drawlist(width=self.w, height=self.h, tag="wind_tunnel_canvas"):
                    dpg.draw_rectangle([0, 0], [self.w, self.h], color=[30, 30, 35, 255], fill=[15, 15, 20, 255])
                    dpg.draw_circle([self.obj_x, self.obj_y], self.obj_radius, color=[200, 50, 50, 255], fill=[200, 50, 50, 255], tag="aero_object")
                    for p in self.particles:
                        dpg.draw_circle([p['x'], p['y']], 2, color=[0, 200, 255, 255], fill=[0, 200, 255, 255], tag=p['tag'])
                dpg.add_spacer(height=20)
                self.create_line_plot("Drag Force Telemetry", "Force (N)", "Drag_series_tag", [-10, 100], "Drag")
        dpg.set_primary_window("main_window", True)
        threading.Thread(target=self.stream_simulation, daemon=True).start()
    def create_line_plot(self, title, y_label, tag, y_limits, series_label):
        with dpg.plot(label=title, height=280, width=-1):
            dpg.add_plot_legend()
            dpg.add_plot_axis(dpg.mvXAxis, label="Timeline (Seconds)")
            y_axis = dpg.add_plot_axis(dpg.mvYAxis, label=y_label)
            dpg.set_axis_limits(y_axis, y_limits[0], y_limits[1])
            dpg.add_line_series([], [], label=series_label, parent=y_axis, tag=tag)
    def stream_simulation(self):
        while dpg.is_dearpygui_running():
            frame_start = time.perf_counter()
            while self.paused:
                time.sleep(0.1)
                if not dpg.is_dearpygui_running():
                    return
                frame_start = time.perf_counter()
            current_vel = self.ENV_PARAMS['Base_Velocity'] * self.SPEEDS[self.speed_idx]
            for p in self.particles:
                p['x'] += current_vel
                dx = p['x'] - self.obj_x
                dy = p['y'] - self.obj_y
                dist = math.hypot(dx, dy)
                if dist < self.obj_radius + 40:
                    angle = math.atan2(dy, dx)
                    p['y'] += math.sin(angle) * (current_vel * 0.5)
                if p['x'] > self.w:
                    p['x'] = 0.0
                    p['y'] = p['start_y']
                dpg.configure_item(p['tag'], center=[p['x'], p['y']])
            self.elapsed += 0.016
            area = (self.obj_radius * 2) / 100.0 
            drag_force = 0.5 * self.ENV_PARAMS['Rho'] * (current_vel ** 2) * self.ENV_PARAMS['Object_CD'] * area
            self.t_data.append(self.elapsed)
            self.drag_data.append(drag_force)
            if len(self.t_data) > self.max_history:
                self.t_data.pop(0)
                self.drag_data.pop(0)
            dpg.set_value("Drag_series_tag", [self.t_data, self.drag_data])
            dpg.set_value("drag_text_tag", f"Est. Drag Force: {drag_force:.2f} N")
            execution_time = time.perf_counter() - frame_start
            remaining_sleep = 0.016 - execution_time
            if remaining_sleep > 0:
                time.sleep(remaining_sleep)
    def pause_playback(self):
        self.paused = True
    def resume_playback(self):
        self.paused = False
    def decrease_speed(self):
        if self.speed_idx > 0:
            self.speed_idx -= 1
            dpg.set_value("speed_indicator_tag", f"Sim Speed: {self.SPEEDS[self.speed_idx]}x")
    def increase_speed(self):
        if self.speed_idx < len(self.SPEEDS) - 1:
            self.speed_idx += 1
            dpg.set_value("speed_indicator_tag", f"Sim Speed: {self.SPEEDS[self.speed_idx]}x")
if __name__ == "__main__":
    app = AeroSimulatorApp()
    app.run()
