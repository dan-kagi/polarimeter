import math
import csv
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression

class MalusPocket:
    def __init__(self, dictData):
        self.delta_step = None
        self.lim_value = None
        self.data = dictData
        self.conc = dictData['conc']
        self.angles = dictData['angles']
        self.intensities = dictData['intensities']
        self.norm_intensities = None
        self._normalize()
        
    def _normalize(self):
        max_intensity = max(self.intensities)
        min_intensity = min(self.intensities)
        self.norm_intensities =[(intensity - min_intensity) / (max_intensity - min_intensity) for intensity in self.intensities]
        
    def set_parameters(self, delta_step, lim_value):
        self.delta_step = delta_step
        self.lim_value = lim_value       

    def _change_angle_set(self, delta, change):
        new_angles = []
        if (change == 'increment'):
            new_angles = [angle + delta if angle + delta < 360 else angle + delta - 360 for angle in self.angles]
        else:
           new_angles = [360 + angle - delta if angle - delta < 0 else angle - delta for angle in self.angles]
        return new_angles

    
    def _list_malus_models(self, change):
        malus_models = []
        deltas = []
        total = 0
        while total <= 180:
            deltas.append(total)
            total += self.delta_step
        for delta in deltas:
            new_angle_set = self._change_angle_set(delta, change)
            squared_sin = [math.sin(angle * math.pi / 180)**2
                           for angle in new_angle_set]
            x = np.array(squared_sin).reshape(-1,1)
            y = np.array(self.norm_intensities)
            model = LinearRegression().fit(x,y)
            if change == 'increment':
                malus_models.append({'delta': delta,
                                     'r_squared': model.score(x,y),
                                     'slope': model.coef_[0],
                                     'intercept':model.intercept_})
            else:
                 malus_models.append({'delta': -delta,
                                     'r_squared': model.score(x,y),
                                     'slope': model.coef_[0],
                                     'intercept':model.intercept_})
        return malus_models


    def _find_first_delta(self, change):
        if self.delta_step and self.lim_value:
            first_best_model = {'delta': 0,
                                    'r_squared': 0,
                                    'slope': 0,
                                    'intercept':0}
            models = self._list_malus_models(change)
            first_time = False
            n = len(models)
            for i in range(1, n):
                cond1 = models[i]['slope'] > 0
                cond2 = models[i]['r_squared'] >  models[i-1]['r_squared']
                cond3 = models[i]['r_squared'] > self.lim_value
                if cond1 and cond2 and cond3:
                    first_time = True
                    first_best_model['delta'] = models[i]['delta']
                    first_best_model['r_squared'] = models[i]['r_squared']
                    first_best_model['slope'] = models[i]['slope']
                    first_best_model['intercept'] = models[i]['intercept']
                if models[i]['r_squared'] < self.lim_value and first_time == True:
                    break
            return first_best_model


    def best_model(self):
        best_model = {'type':None, 'rotation_angle': None, 'r_squared': None, 'slope': None, 'intercept':None}
        incrementing = self._find_first_delta('increment')
        decrementing = self._find_first_delta('decrement')
        if abs(incrementing['delta']) < abs(decrementing['delta']):
            best_model['type'] = 'levorotatory'
            best_model['rotation_angle'] = -incrementing['delta']
            best_model['r_squared'] = incrementing['r_squared']
            best_model['slope'] = incrementing['slope']
            best_model['intercept'] = incrementing['intercept']
        else:
            best_model['type'] = 'dextrorotatory'
            best_model['rotation_angle'] = -decrementing['delta']
            best_model['r_squared'] = decrementing['r_squared']
            best_model['slope'] = decrementing['slope']
            best_model['intercept'] = decrementing['intercept']
        return best_model


    def plot_best_malus_model(self):
        best_model = self.best_model()
        optR = best_model['rotation_angle']
        d = -optR
        rad_d = d * math.pi / 180
        kind = best_model['type']
        rsquared = best_model['r_squared']

        angles = [angle for angle in range(0,361)]
        rad_angles = [angle * math.pi / 180 for angle in angles]
        squared_sin = [math.sin(rad_angle + rad_d)**2 for rad_angle in rad_angles ]
        y_reference = [1 * math.sin(rad_angle)**2 for rad_angle in rad_angles] 
        y_predicted = [best_model['intercept'] + best_model['slope']* value for value in squared_sin]
        plt.close()
        plt.figure(figsize=(16, 8)) 
        plt.rc('axes', titlesize = 18) 
        plt.rc('axes', labelsize = 18) 
        plt.rc('xtick', labelsize = 14) 
        plt.rc('ytick', labelsize = 14) 
        plt.rc('legend', fontsize = 16) 
        plt.scatter(self.angles, self.norm_intensities, color='red')
        plt.plot(angles, y_reference, color='blue', linestyle= 'dotted', label='Reference Malus Model')
        plt.plot(angles, y_predicted, color='red', label='Dislocated Malus Model')
        title_text = f"BMMA OUTPUT ({kind} / optical rotation: {'+' if kind == 'dextrorotatory' else ''}{round(optR,1)}$\degree$ / r-squared: {round(rsquared,4)})"
        plt.title(title_text)
        plt.xlabel('Angle$\degree$')
        plt.ylabel('0-1 normalized intensity')
        plt.legend(fontsize=14)
        plt.gca().set_xticks(np.arange(0, 361, 20))
        plt.show()
    

class MalusCAL:
    def __init__(self, data_path):
        self.data_path = data_path
        self.delta_step =  None
        self.lim_value = None
        self.conc_unit = None
        self.malus_pockets = []
        self.model_parameters = {'r_squared':None, 'slope': None, 'intercept':None}
        self._get_data()
           
    def _get_data(self):
        with open(self.data_path, mode='r') as file:
            csvFile = csv.reader(file)
            datalines = [line for line in csvFile]
            dictData = {'conc': None, 'angles': [], 'intensities': []}
            n = len(datalines)
            previousLine = None
            for i in range(0,n):
                if i != 0:
                    previousLine = datalines[i-1]
                line = datalines[i]
                id = int(line[0])
                self.conc_unit = line[5]
                if previousLine and id != int(previousLine[0]):
                    mp = MalusPocket(dictData)
                    self.malus_pockets.append({'id': int(previousLine[0]), 'rstep': int(previousLine[4]) ,'malus_pocket': mp})
                    dictData = {'conc': None, 'angles': [], 'intensities': []}
                    conc = float(line[1])
                    angle = int(line[2])
                    intensity = float(line[3])
                    dictData['conc'] = conc
                    dictData['angles'].append(angle)
                    dictData['intensities'].append(intensity)
                elif previousLine and i == n - 1:
                    conc = float(line[1])
                    angle = int(line[2])
                    intensity = float(line[3])
                    dictData['conc'] = conc
                    dictData['angles'].append(angle)
                    dictData['intensities'].append(intensity)
                    mp = MalusPocket(dictData)
                    self.malus_pockets.append({'id': int(id), 'rstep': int(line[4]), 'malus_pocket': mp})
                else:
                    conc = float(line[1])
                    angle = int(line[2])
                    intensity = float(line[3])
                    dictData['conc'] = conc
                    dictData['angles'].append(angle)
                    dictData['intensities'].append(intensity)
            
            
    def calibrate(self, delta_step, lim_value):
        if delta_step and lim_value and self.malus_pockets:
            selected_pockets = []
            for pocket in self.malus_pockets:
                if pocket['malus_pocket'].conc != 0:
                    selected_pockets.append(pocket)
            concs = [pocket['malus_pocket'].conc for pocket in selected_pockets]
            for pocket in selected_pockets:
                pocket['malus_pocket'].set_parameters(delta_step, lim_value)
            angles = [pocket['malus_pocket'].best_model()['rotation_angle'] for pocket in selected_pockets]
            x = np.array(concs).reshape(-1,1)
            y = np.array(angles)
            model = LinearRegression().fit(x,y)
            self.model_parameters['r_squared'] = model.score(x,y)
            self.model_parameters['slope'] = model.coef_[0]
            self.model_parameters['intercept'] = model.intercept_
            rsquared = round(self.model_parameters['r_squared'],4) 
            slope = round(self.model_parameters['slope'],4)
            intercept = round(self.model_parameters['intercept'],4)
            predicted = model.predict(x).tolist()
            plt.close()
            plt.figure(figsize=(16, 8)) 
            plt.rc('axes', titlesize = 18) 
            plt.rc('axes', labelsize = 18) 
            plt.rc('xtick', labelsize = 14) 
            plt.rc('ytick', labelsize = 14) 
            plt.scatter(concs, angles, color='red')
            plt.plot(concs, predicted, color='black')
            plt.title('Calibration curve')
            plt.xlabel(f'Concentration {self.conc_unit}')
            plt.ylabel('Angle$\degree$')
            plt.show()
               

    def show_malus_models(self, delta_step, lim_value):
         angles = [angle for angle in range(0,361)]
         rad_angles = [angle * math.pi / 180 for angle in angles]
         if delta_step and lim_value:
            if self.malus_pockets:
                plt.close()
                plt.figure(figsize=(16, 8)) 
                plt.rc('axes', titlesize = 18) 
                plt.rc('axes', labelsize = 18) 
                plt.rc('xtick', labelsize = 14) 
                plt.rc('ytick', labelsize = 14) 
                plt.rc('legend', fontsize = 16) 
                for pocket in self.malus_pockets:
                    pocket['malus_pocket'].set_parameters(delta_step, lim_value)
                    model = pocket['malus_pocket'].best_model()
                    kind = model['type']
                    optR = model['rotation_angle']
                    d = -optR
                    rad_d = d * math.pi / 180
                    squared_sin = [math.sin(rad_angle + rad_d) ** 2 for rad_angle in rad_angles]
                    y_predicted = [model['intercept'] + model['slope']*value for value in squared_sin ]
                    showOptR = f"{'+' if kind == 'dextrorotatory' else ''}{round(optR,1)}"
                    
                    plt.rcParams['font.size'] = 18
                    plt.plot(angles, y_predicted, label=f"{pocket['malus_pocket'].conc} {self.conc_unit} / OPT-ROT.: {showOptR}$\degree$")
                plt.title('BMMA Curves')
                plt.xlabel('Ângle$\degree$')
                plt.ylabel('0-1 normalized intensity')
                plt.legend(loc='lower right')
                plt.gca().set_xticks(np.arange(0, 361, 20))
                plt.show()
    

    def predict_conc(self, given_angle):
        if self.model_parameters['r_squared'] and self.model_parameters['slope'] and self.model_parameters['intercept']:
            conc = (given_angle - self.model_parameters['intercept']) / self.model_parameters['slope']
            return conc
    
