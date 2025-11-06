import customtkinter as ctk
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')
import time
import csv
from tkinter import messagebox
from arduino import Board
from malus import MalusPocket, MalusCAL

class PolInterface(ctk.CTk):
  def __init__(self):
    super().__init__()
    self.title('KODI LEE POLARIMETER')
    screen_width = self.winfo_screenwidth()
    screen_height = self.winfo_screenheight()
    Wweight = 1
    Hweight = 1
    window_width = int(Wweight * screen_width)
    window_height = int(Hweight * screen_height)
    center_x = int(screen_width / 2 - window_width / 2)
    center_y = int(screen_height / 2 - window_height / 2)
    self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')    
    self.columnconfigure(0, weight=1)
    self.configure(fg_color='green')

    self.board = None
    self.FLAG_isConnected = False
    self.FLAG_isLightSourceON = False

    self.opt_pocket_conc = None
    self.opt_pocket_unit = None
    self.opt_pocket_rotation_step = None
    self.opt_pocket_change_rate = None
    self.opt_pocket_min_rsquared = None
    self.opt_pocket_malus = {'conc': None, 'angles': [], 'intensities':[]}
    self.opt_pocket_light_intensity_labels = []
    self.FLAG_readings_created = False
    self.LIST_OF_FLAGS_readings_check = []

    self.malusCAL = None
    self.cal_bmma_opt_rot_labels = []
    self.FLAG_cal_pocket_wasLoaded = False
    

    #title
    self.title_frame = ctk.CTkFrame(self, fg_color='orange')
    self.pol_label = ctk.CTkLabel(self.title_frame, text='KODI LEE POLARIMETER', text_color='black',
                                      font=('vermont', 18, 'bold'))
    self.pol_label.pack(fill='both', expand='true')
    self.title_frame.pack(fill='x')
    #title end

    #arduino configuration frame
    self.arduino_config_frame = ctk.CTkFrame(self, border_width=2, fg_color = 'green')
    self.arduino_config_frame.columnconfigure((0,1,2,3,4,5), weight=1)
     
    self.port_frame = ctk.CTkFrame(self.arduino_config_frame, fg_color = 'green')
    self.port_label = ctk.CTkLabel(self.port_frame, text='PORT:', font=('vermont', 14, 'bold'))
    self.port_entry = ctk.CTkEntry(self.port_frame, font=('vermont', 14, 'bold'), width=80)
    self.port_label.grid(row=0, column=0)
    self.port_entry.grid(row=0, column=1)

    self.led_pin_frame = ctk.CTkFrame(self.arduino_config_frame, fg_color = 'green')
    self.led_pin_label = ctk.CTkLabel(self.led_pin_frame, text='LED PIN:', font=('vermont', 14, 'bold'))
    self.led_pin_combobox = ctk.CTkComboBox(self.led_pin_frame, font=('vermont', 14, 'bold'), values=[f'{i}' for i in range(2,14)])
    self.led_pin_label.grid(row=0, column=0)
    self.led_pin_combobox.grid(row=0, column=1)

    self.ldr_pin_frame = ctk.CTkFrame(self.arduino_config_frame, fg_color = 'green')
    self.ldr_pin_label = ctk.CTkLabel(self.ldr_pin_frame, text='LDR PIN:', font=('vermont', 14, 'bold'))
    self.ldr_pin_combobox = ctk.CTkComboBox(self.ldr_pin_frame, font=('vermont', 14, 'bold'), values=[f'{i}' for i in range(0,6)])
    self.ldr_pin_label.grid(row=0, column=0)
    self.ldr_pin_combobox.grid(row=0, column=1)

    self.repetition_number_frame = ctk.CTkFrame(self.arduino_config_frame, fg_color = 'green')
    self.repetition_number_label = ctk.CTkLabel(self.repetition_number_frame, text='NUMBER OF REPETITION:', font=('vermont', 14, 'bold'))
    self.repetition_number_combobox = ctk.CTkComboBox(self.repetition_number_frame, font=('vermont', 14, 'bold'), values=[f'{i}' for i in range(1,11)])
    self.repetition_number_label.grid(row=0, column=0)
    self.repetition_number_combobox.grid(row=0, column=1)

    self.connect_button = ctk.CTkButton(self.arduino_config_frame, text='CONNECT', 
                          width=150, font=('vermont', 14, 'bold'))
    self.led_button = ctk.CTkButton(self.arduino_config_frame, text = 'LIGHT SOURCE OFF',  
                                    width=150, font=('vermont', 14, 'bold'))

    self.port_frame.grid(row=0, column=0, pady=5)
    self.led_pin_frame.grid(row=0, column=1, pady=5)
    self.ldr_pin_frame.grid(row=0, column=2, pady=5)
    self.repetition_number_frame.grid(row=0, column=3, pady=5)
    self.connect_button.grid(row=0, column=4, pady=5)
    self.led_button.grid(row=0, column=5, pady=5)

    self.arduino_config_frame.pack(fill='x', pady=5, padx=10)
    #arduino configuration frame end

    #simple readings
    self.single_reading_frame = ctk.CTkFrame(self, fg_color='green')
    self.single_reading_frame.columnconfigure((0,1), weight=1)
    self.single_read_button = ctk.CTkButton(self.single_reading_frame, text='READ', font=('vermont', 14, 'bold'))
    self.single_reading_output_label = ctk.CTkLabel(self.single_reading_frame, text = 0.0000, corner_radius = 5, fg_color = 'black', text_color='white', font=('vermont', 14, 'bold'), width = 150)
    
    self.single_read_button.grid(row=0, column=0, sticky='e', pady=5)
    self.single_reading_output_label.grid(row=0, column=1, sticky='w', padx=10, pady=5)

    self.single_reading_frame.pack(fill='x', padx=10)
    #simple readings end

    #Rotation angle pocket | calibration pocket
    self.bmma_frame = ctk.CTkFrame(self, fg_color='green')
    self.bmma_frame.columnconfigure((0,1), weight=1)
    self.bmma_frame.pack(fill='x', padx=10, pady=5)

    #Rotation angle pocket
    self.bmma_label = ctk.CTkLabel(self.bmma_frame, text='BEST MALUS MODEL ALGORITHM TO FIND OPTICAL ROTATION', font=('vermont', 14, 'bold'))
    self.optical_rotation_pocket_frame = ctk.CTkFrame(self.bmma_frame, border_width=2, fg_color='green')
    self.cal_pocket_frame = ctk.CTkFrame(self.bmma_frame, border_width=2, fg_color='green')
    self.bmma_label.grid(row=0, column=0, columnspan=2, pady=2)
    self.optical_rotation_pocket_frame.grid(row=1, column=0, padx=5, pady=5, sticky='ew')
    self.cal_pocket_frame.grid(row=1, column=1, padx=5, pady=3, sticky='ew')

    #IN THE OPTICAL POCKET  
    self.solution_info_frame = ctk.CTkFrame(self.optical_rotation_pocket_frame, fg_color='green')
    self.solution_info_frame.columnconfigure((0,1,2), weight=1)
    self.solution_info_frame.pack(fill='x', padx=5, pady=5)

    self.optical_rotation_pocket_label = ctk.CTkLabel(self.solution_info_frame, text='OPTICAL POCKET', corner_radius=5, fg_color='orange', text_color = 'black', font=('vermont', 14, 'bold'))
    self.optical_rotation_pocket_label.grid(row=0, column=0, sticky='ew')

    self.conc_frame = ctk.CTkFrame(self.solution_info_frame, fg_color='green')
    self.conc_frame.grid(row=0, column=1)
    self.conc_label = ctk.CTkLabel(self.conc_frame, text='CONCENTRATION:', font=('vermont', 14, 'bold'))
    self.conc_entry = ctk.CTkEntry(self.conc_frame, placeholder_text='CONCENTRATION', font=('vermont', 14, 'bold'))
    self.conc_label.grid(row=0, column=0)
    self.conc_entry.grid(row=0, column=1)

    self.conc_unit_frame = ctk.CTkFrame(self.solution_info_frame, fg_color='green')
    self.conc_unit_frame.grid(row=0, column=2)
    self.conc_unit_label = ctk.CTkLabel(self.conc_unit_frame, text='UNIT:', font=('vermont', 14, 'bold'))
    self.conc_unit_entry = ctk.CTkEntry(self.conc_unit_frame, placeholder_text='UNIT', font=('vermont', 14, 'bold'))
    self.conc_unit_label.grid(row=0, column=0)
    self.conc_unit_entry.grid(row=0, column=1)
    
    
    self.bmma_parameter_frame = ctk.CTkFrame(self.optical_rotation_pocket_frame, fg_color='green')
    self.bmma_parameter_frame.columnconfigure((0,1,2), weight=1)
    self.bmma_parameter_frame.pack(fill='x', padx=5, pady=10)

    self.rotation_step_frame = ctk.CTkFrame(self.bmma_parameter_frame, fg_color='green')
    self.rotation_step_label = ctk.CTkLabel(self.rotation_step_frame, text='ROTATION STEP:', font=('vermont', 14, 'bold'))
    self.rotation_step_combobox = ctk.CTkComboBox(self.rotation_step_frame, values=['10','20', '30','40'], width=65, font=('vermont', 14, 'bold'))
    self.rotation_step_label.grid(row=0, column=0)
    self.rotation_step_combobox.grid(row=0, column=1)

    self.change_rate_frame = ctk.CTkFrame(self.bmma_parameter_frame, fg_color='green')
    self.change_rate_label = ctk.CTkLabel(self.change_rate_frame, text='CHANGE RATE:', font=('vermont', 14, 'bold'))
    self.change_rate_combobox = ctk.CTkComboBox(self.change_rate_frame, values=['0.1','0.5'], width=65, font=('vermont', 14, 'bold'))
    self.change_rate_label.grid(row=0, column=0)
    self.change_rate_combobox.grid(row=0, column=1)

    self.min_rSquared_frame = ctk.CTkFrame(self.bmma_parameter_frame, fg_color='green')
    self.min_rSquared_label = ctk.CTkLabel(self.min_rSquared_frame, text='MIN R-SQUARED (0.8-0.9):', font=('vermont', 14, 'bold'))
    self.min_rSquared_entry = ctk.CTkEntry(self.min_rSquared_frame, width=55, font=('vermont', 14, 'bold'))
    self.min_rSquared_label.grid(row=0, column=0)
    self.min_rSquared_entry.grid(row=0, column=1)

    self.rotation_step_frame.grid(row=0, column=0)
    self.change_rate_frame.grid(row=0, column=1, padx=10)
    self.min_rSquared_frame.grid(row=0, column=2)
    
    #readings
    self.readings_frame = ctk.CTkFrame(self.optical_rotation_pocket_frame, fg_color='green')
    self.readings_frame.columnconfigure((0,1), weight=1)
    self.readings_frame.pack(fill='x', padx=5)
    self.readings_button = ctk.CTkButton(self.readings_frame, text='READINGS', font=('vermont', 14, 'bold'))
    self.send_to_cal_pocket_button = ctk.CTkButton(self.readings_frame, text='SEND TO CAL POCKET', font=('vermont', 14, 'bold'))
    self.readings_button.grid(row=0, column=0, sticky='ew', padx=2)
    self.send_to_cal_pocket_button.grid(row=0, column=1, sticky='ew', padx=2)
    
    #optical rotation
    self.optical_rotation_frame = ctk.CTkFrame(self.optical_rotation_pocket_frame, fg_color='green')
    self.optical_rotation_frame.pack(fill='x', pady=5, padx=5)
    self.optical_rotation_frame.columnconfigure((0,1,2), weight=1)
    self.optical_rotation_button = ctk.CTkButton(self.optical_rotation_frame, text='OPTICAL ROTATION', font=('vermont', 14, 'bold'))
    self.optical_rotation_label = ctk.CTkLabel(self.optical_rotation_frame, text='0.0', corner_radius = 5,fg_color='black', text_color='white', width=80,  font=('vermont', 14, 'bold'))
    self.clear_readings_button = ctk.CTkButton(self.optical_rotation_frame, text='CLEAR READINGS',  font=('vermont', 14, 'bold'))
    self.optical_rotation_button.grid(row=0, column=0, sticky='ew')
    self.optical_rotation_label.grid(row=0, column=1, sticky='ew', padx=2)
    self.clear_readings_button.grid(row=0, column=2, sticky='ew')
   
    #malus pocket scroll bar
    self.malus_pocket_frame = ctk.CTkScrollableFrame(self.optical_rotation_pocket_frame,orientation='vertical', fg_color = ("gray80", "gray21"), height=290)
    self.malus_pocket_frame.columnconfigure((0,1,2,4), weight=1)
    self.malus_pocket_frame.pack(fill='x', padx=5, pady=10)

    

    #IN THE CAL POCKET

    #malus parameters
    self.cal_malus_parameter_frame = ctk.CTkFrame(self.cal_pocket_frame, fg_color='green')
    self.cal_malus_parameter_frame.columnconfigure(0, weight=1)
    self.cal_malus_parameter_frame.columnconfigure(1, weight=1)
    self.cal_malus_parameter_frame.columnconfigure(2, weight=2)
    self.cal_malus_parameter_frame.columnconfigure(3, weight=2)
    self.cal_malus_parameter_frame.pack(fill='x', padx=5, pady=5)

    self.cal_pocket_label = ctk.CTkLabel(self.cal_malus_parameter_frame, text='CAL POCKET', corner_radius=5, text_color = 'black', fg_color='orange',font=('vermont', 14,'bold'))
    self.cal_load_button = ctk.CTkButton(self.cal_malus_parameter_frame, text='LOAD', width=70, font=('vermont', 14, 'bold'))


    self.cal_change_rate_frame = ctk.CTkFrame(self.cal_malus_parameter_frame, fg_color='green')
    self.cal_change_rate_label = ctk.CTkLabel(self.cal_change_rate_frame, text='CHANGE RATE:', font=('vermont', 14, 'bold'))
    self.cal_change_rate_combobox = ctk.CTkComboBox(self.cal_change_rate_frame, width=65, values= ['0.1', '0.5'], font=('vermont', 14, 'bold'))
    self.cal_change_rate_label.grid(row=0, column=0)
    self.cal_change_rate_combobox.grid(row=0, column=1)

    self.cal_min_rSquared_frame = ctk.CTkFrame(self.cal_malus_parameter_frame, fg_color='green')
    self.cal_min_rSquared_label = ctk.CTkLabel(self.cal_min_rSquared_frame, text='MIN R-SQUARED (0.8-0.9):', font=('vermont', 14, 'bold'))
    self.cal_min_rSquared_entry = ctk.CTkEntry(self.cal_min_rSquared_frame, width=55, font=('vermont', 14, 'bold'))
    self.cal_min_rSquared_label.grid(row=0, column=0)
    self.cal_min_rSquared_entry.grid(row=0, column=1)

    self.cal_pocket_label.grid(row=0, column=0, sticky='ew')
    self.cal_load_button.grid(row=0, column=1)
    self.cal_change_rate_frame.grid(row=0, column=2)
    self.cal_min_rSquared_frame.grid(row=0, column=3)

    #cal buttons
    self.cal_frame = ctk.CTkFrame(self.cal_pocket_frame, fg_color='green')
    self.cal_frame.columnconfigure((0,1), weight=1)
    self.cal_frame.pack(fill='x', padx=5, pady=5)

    self.cal_button = ctk.CTkButton(self.cal_frame, text='CALIBRATE', font=('vermont', 14,'bold'))
    self.show_malus_models_button = ctk.CTkButton(self.cal_frame, text='SHOW BMMA MODELS', font=('vermont', 14,'bold'))
    self.cal_button.grid(row=0, column=0, sticky='ew', padx=2)
    self.show_malus_models_button.grid(row=0, column=1, sticky='ew', padx=2) 
    
    #cal parameters
    self.cal_parameter_frame = ctk.CTkFrame(self.cal_pocket_frame, fg_color='green')
    self.cal_parameter_frame.columnconfigure((0,1,2), weight=1)
    self.cal_parameter_frame.pack(fill='x', padx=5, pady=5)

    self.cal_rSquared_frame = ctk.CTkFrame(self.cal_parameter_frame, fg_color='green')
    self.cal_rSquared_label = ctk.CTkLabel(self.cal_rSquared_frame, text='R-SQUARED:', font=('vermont', 14,'bold'))
    self.cal_show_rSquared_label = ctk.CTkLabel(self.cal_rSquared_frame, text='',corner_radius = 5, fg_color='black', width=110, font=('vermont', 14,'bold'))
    self.cal_rSquared_label.grid(row=0, column=0, padx=2,sticky='ew')
    self.cal_show_rSquared_label.grid(row=0, column=1, sticky='ew')

    self.cal_slope_frame = ctk.CTkFrame(self.cal_parameter_frame, fg_color='green')
    self.cal_slope_label = ctk.CTkLabel(self.cal_slope_frame, text='SLOPE:', font=('vermont', 14,'bold'))
    self.cal_show_slope_label = ctk.CTkLabel(self.cal_slope_frame, text='',corner_radius = 5, fg_color='black', width=110, font=('vermont', 14,'bold'))
    self.cal_slope_label.grid(row=0, column=0, padx=2, sticky='ew')
    self.cal_show_slope_label.grid(row=0, column=1, sticky='ew')

    self.cal_intercept_frame = ctk.CTkFrame(self.cal_parameter_frame, fg_color='green')
    self.cal_intercept_label = ctk.CTkLabel(self.cal_intercept_frame, text='INTERCEPT:', font=('vermont', 14,'bold'))
    self.cal_show_intercept_label = ctk.CTkLabel(self.cal_intercept_frame, text='',corner_radius = 5, fg_color='black', width=110, font=('vermont', 14,'bold'))
    self.cal_intercept_label.grid(row=0, column=0, padx=2, sticky='ew')
    self.cal_show_intercept_label.grid(row=0, column=1, sticky='ew')

    self.cal_rSquared_frame.grid(row=0, column=0, sticky='ew')
    self.cal_slope_frame.grid(row=0, column=1, sticky='ew')
    self.cal_intercept_frame.grid(row=0, column=2, sticky='ew')

    #predictions
    self.prediction_frame = ctk.CTkFrame(self.cal_pocket_frame, fg_color='green')
    self.prediction_frame.columnconfigure((0,1,2), weight=1)
    self.prediction_frame.pack(fill='x', padx=5, pady=5)

    self.insert_rotation_angle_frame = ctk.CTkFrame(self.prediction_frame, fg_color='green')
    self.insert_rotation_angle_label = ctk.CTkLabel(self.insert_rotation_angle_frame, text='OPTICAL ROTATION:', font=('vermont', 14,'bold'))
    self.insert_rotation_angle_entry = ctk.CTkEntry(self.insert_rotation_angle_frame, placeholder_text='ANGLE', width=60, font=('vermont', 14, 'bold'))
    self.insert_rotation_angle_label.grid(row=0, column=0, padx=2)
    self.insert_rotation_angle_entry.grid(row=0, column=1)

    self.predict_frame = ctk.CTkFrame(self.prediction_frame, fg_color='green')
    self.predict_button = ctk.CTkButton(self.predict_frame, text='PREDICT', width=80, font=('vermont', 14,'bold'))
    self.predicted_conc_label = ctk.CTkLabel(self.predict_frame, text='', corner_radius = 5, fg_color='black', text_color='white', width=100,font=('vermont', 14, 'bold'))
    self.predict_button.grid(row=0, column=0, padx=2)
    self.predicted_conc_label.grid(row=0, column=1)

    self.clear_cal_pocket = ctk.CTkButton(self.prediction_frame, text='CLEAR ALL', font=('vermont', 14, 'bold'))

    self.insert_rotation_angle_frame.grid(row=0, column=0, sticky='ew')
    self.predict_frame.grid(row=0, column=1, sticky='ew')
    self.clear_cal_pocket.grid(row=0, column=2, sticky='ew')

    #list of malus pockets
    self.cal_malus_pocket_frame = ctk.CTkScrollableFrame(self.cal_pocket_frame,orientation='vertical', height=290)
    self.cal_malus_pocket_frame.columnconfigure((0,1,2,4), weight=1)
    self.cal_malus_pocket_frame.pack(fill='x', padx=5, pady=10)

    #COMMANDS
    self.connect_button.configure(command = self.connect)
    self.led_button.configure(command = self.toggle_light_source_on_off)
    self.single_read_button.configure(command = self.read)
    self.readings_button.configure(command = self.create_readings)
    self.optical_rotation_button.configure(command = self.find_optical_rotation)
    self.send_to_cal_pocket_button.configure(command = self.saveToDataFile)

    self.clear_readings_button.configure(command = self.clear_opt_pocket_readings)
    self.cal_load_button.configure(command = self.load_data)
    self.cal_button.configure(command = self.calibrate)
    self.show_malus_models_button.configure(command = self.plot_bmma_curves)
    self.predict_button.configure(command = self.predict)
    self.clear_cal_pocket.configure(command = self.cal_clear_all)
       
  
  #OPTICAL POCKET#############################################################################################
  def connect(self):
    port = self.port_entry.get().strip()
    led = self.led_pin_combobox.get().strip()
    ldr = self.ldr_pin_combobox.get().strip()
    repetition = self.repetition_number_combobox.get().strip()
    msg = []
    if len(port) > 5:
      msg.append('PORT must have less than or equal to 5 characters!')
    if led:
      try:
        led = int(led)
      except:
        msg.append('LED PIN must be an integer!')
      if led not in [i for i in range(2,14)]:
        msg.append('LED PIN must be between 2 and 13!')
    else:
        msg.append('LED PIN not inserted!')
    if ldr:
      try:
        ldr = int(ldr)
      except:
        msg.append('LDR PIN must be an integer!')
      if ldr not in [i for i in range(0,6)]:
        msg.append('LED PIN must be between 0 and 5!')
    else:
        msg.append('LDR PIN not inserted!')
    if repetition:
      try:
        repetition = int(repetition)
      except:
        msg.append('NUMBER OF REPETITION must be a integer!') 
      if repetition > 10:
        msg.append('NUMBER OF REPETITION greater than 10 is not accepted!')
      if repetition <= 0:
         msg.append('NUMBER OF REPETITION must not be equal to or less than 0!')
    else:
      msg.append('NUMBER OF REPETITION not inserted!')
    
    if len(msg) > 0:
      for m in msg:
        messagebox.showerror('ERROR', m)
    else:
      if not self.FLAG_isConnected:
        try:
          self.board = Board(port=port, source_pin=led, ldr_pin=ldr, repetition=repetition)
          self.connect_button.configure(text = 'CONNECTED', fg_color='red')
          self.board.turn_source_on()
          time.sleep(3)
          self.board.turn_source_off()
          self.FLAG_isConnected = True
          messagebox.showinfo('SUCCESS', 'Successfully connected to the board!')
        except:
          messagebox.showerror('ERROR', 'Wiring must have been wrongly executed! Or PORT might be wrong!')
      else:
        messagebox.showwarning('WARNING', 'The board is disconnected only if you close the KODI LEE POLARIMETER GUI')

  def toggle_light_source_on_off(self):
    if self.FLAG_isConnected:
      if not self.FLAG_isLightSourceON:
        self.board.turn_source_on()
        self.FLAG_isLightSourceON = True
        self.led_button.configure(text='LIGHT SOURCE ON', fg_color='red')
      else:
        self.board.turn_source_off()
        self.FLAG_isLightSourceON = False
        self.led_button.configure(text='LIGHT SOURCE OFF', fg_color='orange')
    else:
      messagebox.showwarning('WARNING', 'First connect the Arduino board!')

  def read(self):
    if not self.FLAG_isConnected:
      messagebox.showwarning('WARNING', 'Firstly connect the Arduino board! Then press LIGHT SOURCE OFF to turn it ON!!')
      return
    if not self.FLAG_isLightSourceON:
      messagebox.showwarning('WARNING', 'Press LIGHT SOURCE OFF to turn it ON!!')
      return
    try:
      light_intensity = round(self.board.read(), 5)
      self.single_reading_output_label.configure(text=f'{light_intensity}')
    except:
      messagebox.showerror("ERROR", "Something is wrong with the LDR detector! Or PORT, LED PIN and LDR PIN were not correctly informed! In this case, close and reopen the system and inform the parameters correctly!")
    

  def create_readings(self):
    if self.FLAG_readings_created:
      messagebox.showwarning('WARNING', 'READINGS already created!!')
      return
    self.opt_pocket_conc = self.conc_entry.get().strip()
    self.opt_pocket_unit = self.conc_unit_entry.get().strip()
    self.opt_pocket_rotation_step = self.rotation_step_combobox.get().strip()
    msg = []
    if not self.FLAG_isConnected:
      msg.append('Firstly connect to the board! Then turn the light source ON!')
    if not self.FLAG_isLightSourceON:
      msg.append('Press LIGHT SOURCE OFF to toggle it to ON!')
    if self.opt_pocket_conc:
      try:
        self.opt_pocket_conc = float(self.opt_pocket_conc)
        if self.opt_pocket_conc < 0:
          msg.append('CONCENTRATION must be a number greater than or equal to 0!')
      except:
        msg.append('CONCENTRATION must be a number!')
    else:
      msg.append('Insert CONCENTRATION value!')
    if self.opt_pocket_unit:
      if len(self.opt_pocket_unit) > 11:
        msg.append('Insert an UNIT with up to 10 letters!')
      # if not self._isDataFileEmpty() and self.opt_pocket_unit != self._getDataFileUnit():
      #   msg.append('Inserted UNIT is NOT the same UNIT in the DATA FILE! REPLACE UNIT or DELETE DATA FILE!')
    else:
       msg.append('Insert an UNIT!')

    if self.opt_pocket_rotation_step:
      try:
        self.opt_pocket_rotation_step = int(self.opt_pocket_rotation_step)
        if self.opt_pocket_rotation_step != 10 and self.opt_pocket_rotation_step != 20 and self.opt_pocket_rotation_step != 30 and self.opt_pocket_rotation_step != 40:
          msg.append('ROTATION STEP must be 10 or 20!!')
        # if not self._isDataFileEmpty() and self.opt_pocket_rotation_step != self._getDataFileRotationStep():
        #   msg.append('ROTATION STEP is NOT the same ROTATION STEP in the DATA FILE! REPLACE ROTATION STEP or DELETE DATA FILE!')
      except:
        msg.append('ROTATION STEP must be an integer equals to 10 or 20!')
    else:
      msg.append('Insert ROTATION STEP!')
    if msg:
      for m in msg:
        messagebox.showwarning('WARNING', m)
    else:
      self.opt_pocket_malus['conc'] = self.opt_pocket_conc
      n = int(360 / self.opt_pocket_rotation_step + 1)
      number= ctk.CTkLabel(self.malus_pocket_frame, text='NUMBER', font=('vermont', 14, 'bold'), fg_color = ("gray80", "gray21"))
      conc = ctk.CTkLabel(self.malus_pocket_frame, text=f'CONC {self.opt_pocket_unit}', font=('vermont', 14, 'bold'), fg_color = ("gray80", "gray21"))
      read = ctk.CTkLabel(self.malus_pocket_frame, text='ANGLE SET', font=('vermont', 14, 'bold'), fg_color = ("gray80", "gray21"))
      intensity= ctk.CTkLabel(self.malus_pocket_frame, text='TRANSMITTED LIGHT INTENSITY', font=('vermont', 14, 'bold'), fg_color = ("gray80", "gray21"))
      number.grid(row=0, column=0, pady=2)
      conc.grid(row=0, column=1, pady=2)
      read.grid(row=0, column=2, pady=2)
      intensity.grid(row=0, column=3, pady=2)
      for i in range(0, n):
        number_label = ctk.CTkLabel(self.malus_pocket_frame, text=f'{i+1}', font=('vermont', 14, 'bold'), fg_color = ("gray80", "gray21"))
        conc_value_label = ctk.CTkLabel(self.malus_pocket_frame, text=f'{self.opt_pocket_conc}', font=('vermont', 14, 'bold'),fg_color = ("gray80", "gray21"))
        read_button = ctk.CTkButton(self.malus_pocket_frame, text=f'READ - {i*self.opt_pocket_rotation_step}', font=('vermont', 14, 'bold'))
        intensity_value_label = ctk.CTkLabel(self.malus_pocket_frame, text='', font=('vermont', 14, 'bold'),fg_color = ("gray80", "gray21"))
        number_label.grid(row=i+1, column=0, pady=2)
        conc_value_label.grid(row=i+1, column=1, pady=2)
        read_button.grid(row=i+1, column=2, pady=2)
        intensity_value_label.grid(row=i+1, column=3, pady=2)
        self.opt_pocket_malus['angles'].append(i*self.opt_pocket_rotation_step)
        self.opt_pocket_malus['intensities'].append(0)
        self.LIST_OF_FLAGS_readings_check.append(False)
        read_button.configure(command = lambda p = i : self.rotating_read(p))
        self.opt_pocket_light_intensity_labels.append(intensity_value_label)
      self.FLAG_readings_created = True
      
  def rotating_read(self, row_position):
    n = int(360 / self.opt_pocket_rotation_step + 1)
    if self.FLAG_isConnected and self.FLAG_isLightSourceON:
      light_intensity = round(self.board.read(),5)
      self.opt_pocket_malus['intensities'][row_position] = light_intensity
      self.LIST_OF_FLAGS_readings_check[row_position] = True
      self.opt_pocket_light_intensity_labels[row_position].configure(text=f'{light_intensity}')
      if self._count_readings() == n:
        messagebox.showinfo('SUCCESS', 'The 360-rotation data was fully acquired!')
    else:
      messagebox.showerror('ERROR', 'Board must be connected and light source need to be ON!')

  def find_optical_rotation(self):
    self.opt_pocket_change_rate = self.change_rate_combobox.get().strip()
    self.opt_pocket_min_rsquared = self.min_rSquared_entry.get().strip()
    msg = []
    if self.opt_pocket_change_rate:
      try:
        self.opt_pocket_change_rate = float(self.opt_pocket_change_rate)
        if self.opt_pocket_change_rate != 0.1 and self.opt_pocket_change_rate != 0.5:
          msg.append('CHANGE RATE must be 0.1 or 0.5!')
      except:
        msg.append('CHANGE RATE a number equal to 0.1 or 0.5!')
    else:
      msg.append('Insert CHANGE RATE!')

    if self.opt_pocket_min_rsquared:
      try:
        self.opt_pocket_min_rsquared = float(self.opt_pocket_min_rsquared)
        if self.opt_pocket_min_rsquared < 0:
          msg.append('MIN R-SQUARED must not be negative!')
        if self.opt_pocket_min_rsquared < 0.8 or self.opt_pocket_min_rsquared > 0.9:
          msg.append('MIN R-SQUARED must be between 0.8 and 0.9')
      except:
        msg.append('MIN R-SQUARED a number from 0.8 to 0.9!')
    else:
      msg.append('Insert MIN R-SQUARED')
    if msg:
      for m in msg:
        messagebox.showwarning('ERROR', m)
    else:
      if self.FLAG_readings_created:
        n = int(360 / self.opt_pocket_rotation_step + 1)
        if self._count_readings() == n:
          mp = MalusPocket(dictData = self.opt_pocket_malus)
          mp.set_parameters(delta_step = self.opt_pocket_change_rate, lim_value=self.opt_pocket_min_rsquared)
          malus_result = mp.best_model()
          if malus_result['rotation_angle'] == 0 and malus_result['r_squared'] == 0 and malus_result['slope'] == 0 and malus_result['intercept'] == 0:
            messagebox.showerror('ERROR', 'Something went wrong! Maybe the experimental data does not look like any close to Malus Model! In this case repeat the data acquisition! Or try to change the MIN R-SQUARED parameter to lower value!')
          else:
            self.optical_rotation_label.configure(text = f"{'+' if malus_result['type'] == 'dextro' else ''}{round(malus_result['rotation_angle'],1)}")
            mp.plot_best_malus_model()
        else:
          messagebox.showwarning('WARNING', 'READINGS were not finished!')
      else:
        messagebox.showerror('ERROR', 'READINGS space was not even created!')

  def _count_readings(self):
    count = 0
    for check in self.LIST_OF_FLAGS_readings_check:
      if check == True:
        count+=1
    return count
  
  def clear_opt_pocket_readings(self):
    self.opt_pocket_conc = None
    self.opt_pocket_unit = None
    self.opt_pocket_rotation_step = None
    self.opt_pocket_change_rate = None
    self.opt_pocket_min_rsquared = None
    self.FLAG_readings_created = False
    self.opt_pocket_malus['conc'] = None
    self.opt_pocket_malus['angles'].clear()
    self.opt_pocket_malus['intensities'].clear()
    self.LIST_OF_FLAGS_readings_check.clear()
    self.opt_pocket_light_intensity_labels.clear()
    self.optical_rotation_label.configure(text = '0.0')
    for widget in self.malus_pocket_frame.winfo_children():
      widget.destroy()
    
  def saveToDataFile(self):
    cond1 = self._check_reading_completion()
    if not cond1:
      messagebox.showwarning("WARNING", "All readings were NOT COMPLETED!")
      return
    cond2 = self._isDataFileEmpty()
    rstep = self.opt_pocket_rotation_step
    unit = self.opt_pocket_unit
    mp = self.opt_pocket_malus
    if cond2:
      n = len(mp['angles'])
      with open('data.txt', 'a') as file:
        for i in range(0, n):
          line = f"{1},{mp['conc']},{mp['angles'][i]},{mp['intensities'][i]},{rstep},{unit}\n"
          file.write(line)
      messagebox.showinfo('SUCCESS', 'FIRST optical pocket added to DATA FILE!')
    else:
      dt_file_rstep = self._getDataFileRotationStep()
      dt_file_unit = self._getDataFileUnit()
      lastId = self._getDataFileLastId()
      cond3 = dt_file_rstep == rstep
      cond4 = dt_file_unit == unit
      if not cond3:
        messagebox.showerror("ERROR", 'ROTATION STEP from OPTICAL POCKET is not the same ROTATION STEP in the DATA FILE!')
        return     
      if not cond4:
        messagebox.showerror("ERROR", 'UNIT from OPTICAL POCKET is not the same UNIT in the DATA FILE!')
        return
      n = len(mp['angles'])
      with open('data.txt', 'a') as file:
        for i in range(0, n):
          line = f"{lastId+1},{mp['conc']},{mp['angles'][i]},{mp['intensities'][i]},{rstep},{unit}\n"
          file.write(line)
      messagebox.showinfo('SUCCESS', 'New optical pocket was added to DATA FILE!')
    self.FLAG_cal_pocket_wasLoaded = False
    self.load_data()


  def _check_reading_completion(self):
    if self.FLAG_readings_created:
      n = int(360 / self.opt_pocket_rotation_step + 1)
      if self._count_readings() == n:
        return True
    return False
         
  
  def _isDataFileEmpty(self):
    try:
      with open('data.txt', 'r') as file:
        if file.read() == '':
          return True
        else:
          return False
    except:
      return True

  def _getDataFileRotationStep(self):
    try:
      with open('data.txt', 'r') as file:
        lines = file.readlines()
        first_line = lines[0].strip().split(',')
      return int(first_line[4])
    except:
      messagebox.showerror('ERROR', 'It was not possible to access DATA FILE!')
  
  def _getDataFileUnit(self):
    try:
      with open('data.txt', 'r') as file:
        lines = file.readlines()
        first_line = lines[0].strip().split(',')
      return first_line[5]
    except:
      messagebox.showerror('ERROR', 'It was not possible to access DATA FILE!')

  def _getDataFileLastId(self):
    try:
      with open('data.txt', 'r') as file:
        lines = file.readlines()
        n = len(lines)
        last_line = lines[n-1].strip().split(',')
      return int(last_line[0])
    except:
      messagebox.showerror('ERROR', 'It was not possible to access DATA FILE!')


  #END OPTICAL POCKET####################################################################################
  
  #CAL POCKET############################################################################################
  def load_data(self):
    self.cal_bmma_opt_rot_labels.clear()
    if not self.FLAG_cal_pocket_wasLoaded:
      try:
        self.malusCAL = MalusCAL('data.txt')
        if len(self.malusCAL.malus_pockets) == 0:
          messagebox.showwarning('WARNING', "DATA FILE is empty!!")
          return
      except:
        messagebox.showerror('ERROR', "DATA FILE problem! It sounds like DATA FILE doesn't exist!")
        return
      if self.malusCAL:
        self.clear_cal_show_pocket()
        row_idx = 0
        for pocket in  self.malusCAL.malus_pockets:
          pocket_frame = ctk.CTkFrame(self.cal_malus_pocket_frame, border_width=3, fg_color = ("gray80", "gray21"))
          pocket_frame.columnconfigure(0, weight=1)
          pocket_frame.columnconfigure(1, weight=1)
          pocket_frame.columnconfigure(2, weight=1)
          pocket_frame.columnconfigure(3, weight=1)
          pocket_frame.columnconfigure(4, weight=1)
          pocket_frame.pack(fill='x', padx=2, pady=5)
          id_header_label = ctk.CTkLabel(pocket_frame, text='ID', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
          conc_header_label = ctk.CTkLabel(pocket_frame, text=f'CONC {self.malusCAL.conc_unit}', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
          angle_header_label = ctk.CTkLabel(pocket_frame, text='ANGLE', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
          intensity_header_label = ctk.CTkLabel(pocket_frame, text='LIGHT INTENSITY', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
          optical_rot_label = ctk.CTkLabel(pocket_frame, text='OPTICAL ROTATION', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
          id_header_label.grid(row = 0, column = 0, pady=5) 
          conc_header_label.grid(row = 0, column = 1, pady=5) 
          angle_header_label.grid(row = 0, column = 2, pady=5)
          intensity_header_label.grid(row = 0, column = 3, pady=5)
          optical_rot_label.grid(row = 0, column = 4, pady=5)
          
          id_button = ctk.CTkButton(pocket_frame, text=f"{pocket['id']} - DEL", width=50, font=('vermont',14,'bold'))     
          conc_button = ctk.CTkButton(pocket_frame, text=f"BMMA - {pocket['malus_pocket'].conc}", width=80, font=('vermont',14,'bold'))
          id_button.grid(row=1, column=0)
          conc_button.grid(row=1, column=1)
          conc_button.configure(command = lambda mpIdx = (pocket['malus_pocket'], row_idx) : self.single_malus_plot(mpIdx[0], mpIdx[1]))
          id_button.configure(command = lambda id = pocket['id'] : self.remove(id))

          angles_frame = ctk.CTkFrame(pocket_frame, fg_color = ("gray80", "gray21"))
          angles_frame.grid(row=1, column=2, pady=5)
          intensities_frame = ctk.CTkFrame(pocket_frame, fg_color = ("gray80", "gray21"))
          intensities_frame.grid(row=1, column=3, pady=5)
          bmma_opt_rot_label = ctk.CTkLabel(pocket_frame, text='', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
          bmma_opt_rot_label.grid(row=1, column=4)
          self.cal_bmma_opt_rot_labels.append(bmma_opt_rot_label)
          for angle in pocket['malus_pocket'].angles:
            angle_label = ctk.CTkLabel(angles_frame, text=f'{angle}', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
            angle_label.pack(fill='x')
          for intensity in pocket['malus_pocket'].intensities:
            intensity_label = ctk.CTkLabel(intensities_frame, text=f'{intensity}', font=('vermont',14,'bold'), fg_color = ("gray80", "gray21"))
            intensity_label.pack(fill='x')
          
          row_idx = row_idx + 1
        self.cal_load_button.configure(state = 'disabled', text='LOADED')
        self.cal_show_rSquared_label.configure(text='')
        self.cal_show_slope_label.configure(text='')
        self.cal_show_intercept_label.configure(text='')
        self.predicted_conc_label.configure(text='')
        self.malusCAL.model_parameters = {'r_squared':None, 'slope': None, 'intercept':None}
        self.FLAG_cal_pocket_wasLoaded = True
        
      

  def remove(self, id):
    ask = messagebox.askyesno('CONFIRMATION', 'Are you sure do you want to delete this optical pocket?')
    if ask:
      selected_pockets = []
      for pocket in self.malusCAL.malus_pockets:
        if pocket['malus_pocket'].conc != 0:
          selected_pockets.append(pocket)
      if len(selected_pockets) == 2:
        confirmation = messagebox.askyesno('CONFIRMATION', 'ARE YOU REALLY SURE? BECAUSE IF YOU DELETE THIS ONE YOU ARE GOING TO LOSE CALIBRATION!!!!')
        if not confirmation:
          return
      self.FLAG_cal_pocket_wasLoaded = False
      if self.malusCAL:
        if self.malusCAL.malus_pockets:
          for pocket in self.malusCAL.malus_pockets:
            if pocket['id'] == id:
              self.malusCAL.malus_pockets.remove(pocket)
          self.clear_cal_show_pocket()
          self.cal_bmma_opt_rot_labels.clear()
        with open('data.txt', 'w') as file:
          pass
        with open('data.txt', 'a') as file:
          for pocket in self.malusCAL.malus_pockets:
            n = len(pocket['malus_pocket'].angles)
            for i in range(0,n):
              line = f"{pocket['id']},{pocket['malus_pocket'].conc},{pocket['malus_pocket'].angles[i]},{pocket['malus_pocket'].intensities[i]},{pocket['rstep']},{self.malusCAL.conc_unit}\n"
              file.write(line)
        self.load_data()
        if not self.FLAG_cal_pocket_wasLoaded:
          self.cal_load_button.configure(state = 'normal', text='LOAD')
    else:
      return
         
  def clear_cal_show_pocket(self):
    for widtget in self.cal_malus_pocket_frame.winfo_children():
      widtget.destroy()

  def single_malus_plot(self, malus_pocket, row_idx):

    change_rate = self.cal_change_rate_combobox.get().strip()
    min_rsquared = self.cal_min_rSquared_entry.get().strip()
    msg = []
    if change_rate:
      try:
        change_rate = float(change_rate)
        if change_rate != 0.1 and change_rate != 0.5:
          msg.append('CHANGE RATE must be 0.1 or 0.5!')
      except:
        msg.append('CHANGE RATE a number equal to 0.1 or 0.5!')
    else:
      msg.append('Insert CHANGE RATE!')

    if min_rsquared:
      try:
        min_rsquared = float(min_rsquared)
        if min_rsquared < 0:
          msg.append('MIN R-SQUARED must not be negative!')
        if min_rsquared < 0.8:
          msg.append('MIN R-SQUARED must be between 0.8 and 0.9')
      except:
        msg.append('MIN R-SQUARED a number from 0.8 to 0.9!')
    else:
      msg.append('Insert MIN R-SQUARED')
    if msg:
      for m in msg:
        messagebox.showwarning('WARNING', m)
    else:
      malus_pocket.set_parameters(delta_step = change_rate, lim_value = min_rsquared)
      bm = malus_pocket.best_model()
      if bm['rotation_angle'] == 0 and bm['r_squared'] == 0 and bm['slope'] == 0 and bm['intercept'] == 0:
        messagebox.showerror('ERROR', 'Something went wrong! Maybe the experimental data does not look like any close to Malus Model! In this case repeat the data acquisition! Or try to change the MIN R-SQUARED parameter to lower value!')
        return
      optRot = round(bm['rotation_angle'],1)
      kind = bm['type']
      self.cal_bmma_opt_rot_labels[row_idx].configure(text = f"{'+' if kind == 'dextrorotatory' else ''}{optRot}")
      malus_pocket.plot_best_malus_model()

  def calibrate(self):
    if self.FLAG_cal_pocket_wasLoaded:
      selected_pockets = []
      for pocket in self.malusCAL.malus_pockets:
        if pocket['malus_pocket'].conc != 0:
          selected_pockets.append(pocket)
      if len(selected_pockets) < 2:
        messagebox.showerror('ERROR', 'It is not possible to obtain a calibration curve with less than two experimental pockets (zero concentration data is not take into account)!')
        return
      change_rate = self.cal_change_rate_combobox.get().strip()
      min_rsquared = self.cal_min_rSquared_entry.get().strip()
      msg = []
      if change_rate:
        try:
          change_rate = float(change_rate)
          if change_rate != 0.1 and change_rate != 0.5:
            msg.append('CHANGE RATE must be 0.1 or 0.5!')
        except:
          msg.append('CHANGE RATE a number equal to 0.1 or 0.5!')
      else:
        msg.append('Insert CHANGE RATE!')

      if min_rsquared:
        try:
          min_rsquared = float(min_rsquared)
          if min_rsquared < 0:
            msg.append('MIN R-SQUARED must not be negative!')
          if min_rsquared < 0.8 or min_rsquared > 0.9:
            msg.append('MIN R-SQUARED must be between 0.8 and 0.9')
        except:
          msg.append('MIN R-SQUARED a number from 0.8 to 0.9!')
      else:
        msg.append('Insert MIN R-SQUARED')
      if msg:
        for m in msg:
          messagebox.showwarning('WARNING', m)
        return
      else:
        if self.malusCAL:
          self.malusCAL.calibrate(delta_step = change_rate, lim_value = min_rsquared)
          rsquared = round(self.malusCAL.model_parameters['r_squared'],4)
          slope = round(self.malusCAL.model_parameters['slope'], 4)
          intercept = round(self.malusCAL.model_parameters['intercept'], 4)
          self.cal_show_rSquared_label.configure(text=f'{rsquared}', text_color='white')
          self.cal_show_slope_label.configure(text=f'{slope}', text_color='white')
          self.cal_show_intercept_label.configure(text=f'{intercept}', text_color='white')
        else:
          messagebox.showwarning('WARNING', 'Firstly load the data!')
    else:
      messagebox.showwarning('WARNING', 'Press LOAD!')
        

  def plot_bmma_curves(self):
    if self.FLAG_cal_pocket_wasLoaded:
      change_rate = self.cal_change_rate_combobox.get().strip()
      min_rsquared = self.cal_min_rSquared_entry.get().strip()
      msg = []
      if change_rate:
        try:
          change_rate = float(change_rate)
          if change_rate != 0.1 and change_rate != 0.5:
            msg.append('CHANGE RATE must be 0.1 or 0.5!')
        except:
          msg.append('CHANGE RATE a number equal to 0.1 or 0.5!')
      else:
        msg.append('Insert CHANGE RATE!')

      if min_rsquared:
        try:
          min_rsquared = float(min_rsquared)
          if min_rsquared < 0:
            msg.append('MIN R-SQUARED must not be negative!')
          if min_rsquared < 0.8 or min_rsquared > 0.9:
            msg.append('MIN R-SQUARED must be between 0.8 and 0.9')
        except:
          msg.append('MIN R-SQUARED a number from 0.8 to 0.9!')
      else:
        msg.append('Insert MIN R-SQUARED')
      if msg:
        for m in msg:
          messagebox.showwarning('WARNING', m)
      else:
        if self.malusCAL:
          self.malusCAL.show_malus_models(delta_step = change_rate, lim_value = min_rsquared)
        else:
          messagebox.showwarning('WARNING', 'Firstly load the data!')
    else:
      messagebox.showwarning('WARNING', 'Press LOAD!')

  def predict(self):
    if self.malusCAL:
      if self.malusCAL.model_parameters['r_squared'] and self.malusCAL.model_parameters['slope'] and self.malusCAL.model_parameters['intercept']:
        given_angle = self.insert_rotation_angle_entry.get().strip()
        if given_angle:
          try:
            angle = float(given_angle)
          except:
            messagebox.showerror("ERROR", 'ROTATION ANGLE must be a number!')
          predicted_conc = round(self.malusCAL.predict_conc(angle),4)
          self.predicted_conc_label.configure(text = f'{predicted_conc}')
      else:
        messagebox.showerror("ERROR", 'Calibrate first to get model paramaters!')
    else:
      messagebox.showerror("ERROR", 'DATA FILE was not even loaded!')
  
  def cal_clear_all(self):
    ask = messagebox.askyesno('CONFIRMATION', 'ARE YOU SURE??? BECAUSE THIS OPERATION WILL CLEAR THE KODI LEE POLARIMETE LAYOUT AS WELL AS THE DATA FILE!!!!!!!')
    if ask:
      self.malusCAL = None
      self.cal_bmma_opt_rot_labels.clear()
      self.FLAG_cal_pocket_wasLoaded = False
      for widget in self.cal_malus_pocket_frame.winfo_children():
        widget.destroy()
      self.cal_min_rSquared_entry.delete(0, ctk.END)
      self.cal_show_rSquared_label.configure(text='')
      self.cal_show_slope_label.configure(text='')
      self.cal_show_intercept_label.configure(text='')
      self.insert_rotation_angle_entry.delete(0, ctk.END)
      self.predicted_conc_label.configure(text='')
      self.cal_load_button.configure(state = 'normal', text='LOAD')
      with open('data.txt', 'w') as file:
          pass
      messagebox.showinfo('SUCCESS', 'No data in the data file and CAL POCKET layout is clean!')
    else:
      return


