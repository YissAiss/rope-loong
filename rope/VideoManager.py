import os
import cv2
from PIL import Image
import threading
import time
import numpy as np
from skimage import transform as trans
import subprocess
from math import floor, ceil
import bisect
import onnxruntime
import torchvision
import torch
from torchvision import transforms
torchvision.disable_beta_transforms_warning()
from torchvision.transforms import v2
torch.set_grad_enabled(False)
onnxruntime.set_default_logger_severity(4)
import rope.Compat as Compat


device = 'cuda'

lock=threading.Lock()

class VideoManager():  
    def __init__(self, models ):
        self.models = models
        self.swapper_model = []
        self.input_names = []
        self.input_size = []

        self.output_names = []
        self.arcface_dst = np.array( [[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]], dtype=np.float32)     

        self.video_file = []

        self.FFHQ_kps = np.array([[ 192.98138, 239.94708 ], [ 318.90277, 240.1936 ], [ 256.63416, 314.01935 ], [ 201.26117, 371.41043 ], [ 313.08905, 371.15118 ] ])
        
     
        
        self.capture = []
        self.is_video_loaded = False
        self.video_frame_total = None
        self.play = False
        self.current_frame = 0
        self.create_video = False
        self.output_video = []       
        self.file_name = []       

        
        self.frame_timer = 0.0
        
        self.action_q = []
        self.frame_q = []

        self.r_frame_q = []
        self.read_video_frame_q = []
        

        self.found_faces = []

        self.parameters = []


        self.target_video = []

        self.fps = 1.0
        self.temp_file = []


        self.clip_session = []

        self.start_time = []
        self.record = False
        self.output = []
        self.image = []

        self.saved_video_path = []
        self.sp = []
        self.timer = []
        self.fps_average = []
        self.total_thread_time = 0.0
        
        self.start_play_time = []
        self.start_play_frame = []
        
        self.rec_thread = []
        self.markers = []
        self.audio_sp = []
        self.is_image_loaded = False
        self.stop_marker = -1
        self.perf_test = False

        self.control = []

        self.detect_cache = {}
        self.detect_cache_key = None
        self.detect_lock = threading.Lock()
        self.detect_interval = 2
        self.resize_cache = {}
        self.blur_cache = {}
        self.lab_cache = {}



        self.process_q =    {
                            "Thread":                   [],
                            "FrameNumber":              [],
                            "ProcessedFrame":           [],
                            "Status":                   'clear',
                            "ThreadTime":               []
                            }   
        self.process_qs = []
        self.rec_q =    {
                            "Thread":                   [],
                            "FrameNumber":              [],
                            "Status":                   'clear'
                            }   
        self.rec_qs = []

    def assign_found_faces(self, found_faces):
        self.found_faces = found_faces


    def load_target_video( self, file ):
        if self.capture:
            self.capture.release()
            
        self.video_file = file
        self.capture = cv2.VideoCapture(file)
        self.fps = self.capture.get(cv2.CAP_PROP_FPS)
        
        if not self.capture.isOpened():
            print("Cannot open file: ", file)
            
        else:
            self.target_video = file
            self.is_video_loaded = True
            self.is_image_loaded = False
            self.video_frame_total = int(self.capture.get(cv2.CAP_PROP_FRAME_COUNT))
            self.play = False 
            self.current_frame = 0
            self.frame_timer = time.time()
            self.frame_q = []            
            self.r_frame_q = []             
            self.found_faces = []
            self.clear_caches()
            self.add_action("set_slider_length",self.video_frame_total-1)

        self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)        
        success, image = self.capture.read() 
        
        if success:
            crop = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            temp = [crop, False]
            self.r_frame_q.append(temp)
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
    
    def load_target_image(self, file):
        if self.capture:
            self.capture.release()
        self.is_video_loaded = False
        self.play = False 
        self.frame_q = []            
        self.r_frame_q = []
        self.found_faces = []
        self.clear_caches()
        self.image = Compat.imread_unicode(file)
        if self.image is None:
            print('[Rope-龙] 无法读取图片:', file)
            self.is_image_loaded = False
            return
        self.image = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
        temp = [self.image, False]
        self.frame_q.append(temp)

        self.is_image_loaded = True

    
    def add_action(self, action, param):
        temp = [action, param]
        self.action_q.append(temp)    
    
    def get_action_length(self):
        return len(self.action_q)

    def get_action(self):
        action = self.action_q[0]
        self.action_q.pop(0)
        return action
     
    def get_frame(self):
        frame = self.frame_q[0]
        self.frame_q.pop(0)
        return frame
    
    def get_frame_length(self):
        return len(self.frame_q)  
        
    def get_requested_frame(self):
        frame = self.r_frame_q[0]
        self.r_frame_q.pop(0)
        return frame
    
    def get_requested_frame_length(self):
        return len(self.r_frame_q)          
    

    def get_requested_video_frame(self, frame, marker=True):  
        temp = []
        if self.is_video_loaded:
        
            if self.play == True:            
                self.play_video("stop")
                self.process_qs = []
                
            self.current_frame = int(frame)

            self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
            success, target_image = self.capture.read()

            if success:
                target_image = cv2.cvtColor(target_image, cv2.COLOR_BGR2RGB)
                if not self.control['SwapFacesButton']:
                    temp = [target_image, self.current_frame]
                else:
                    try:
                        temp = [self.swap_video(target_image, self.current_frame, marker), self.current_frame]
                    except Exception as e:
                        print('[Rope-龙] 预览换脸异常（显示原图）:', repr(e))
                        temp = [target_image, self.current_frame]

                self.r_frame_q.append(temp)

        elif self.is_image_loaded:
            if not self.control['SwapFacesButton']:
                temp = [self.image, self.current_frame]

            else:
                try:
                    temp = [self.swap_video(self.image, self.current_frame, False), self.current_frame]
                except Exception as e:
                    print('[Rope-龙] 预览换脸异常（显示原图）:', repr(e))
                    temp = [self.image, self.current_frame]

            self.r_frame_q.append(temp)


    def find_lowest_frame(self, queues):
        min_frame=999999999
        index=-1
        
        for idx, thread in enumerate(queues):
            frame = thread['FrameNumber']
            if frame != []:
                if frame < min_frame:
                    min_frame = frame
                    index=idx
        return index, min_frame


    def play_video(self, command):
        self.clear_caches()
        if command == "play":
            self.play = True
            self.fps_average = []            
            self.process_qs = []
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
            self.frame_timer = time.time()
            
            for i in range(self.parameters['ThreadsSlider']):
                    new_process_q = self.process_q.copy()
                    self.process_qs.append(new_process_q)
                    
            
            if self.control['AudioButton']:  
                seek_time = (self.current_frame)/self.fps
                args =  ["ffplay", 
                        '-vn', 
                        '-ss', str(seek_time),
                        '-nodisp',
                        '-stats',
                        '-loglevel',  'quiet', 
                        '-sync',  'audio',
                        self.video_file]

                try:
                    self.audio_sp = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                except Exception as e:
                    print('[Rope-龙] 音频预览启动失败（不影响画面）:', repr(e))
                    self.audio_sp = []
                else:
                    deadline = time.time() + 3.0
                    while time.time() < deadline:
                        line = self.audio_sp.stdout.readline()
                        if not line:
                            break
                        parts = line.split()
                        if not parts:
                            continue
                        try:
                            sought_time = float(parts[0])
                        except ValueError:
                            continue
                        if sought_time >= 0:
                            self.current_frame = int(self.fps * sought_time)
                            self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
                            break


                

        elif command == "stop":
            self.play = False
            self.add_action("stop_play", True)
            
            index, min_frame = self.find_lowest_frame(self.process_qs)
            
            if index != -1:
                self.current_frame = min_frame-1   
            
            if self.control['AudioButton'] and self.audio_sp:
                try:
                    self.audio_sp.terminate()
                except Exception:
                    pass
                self.audio_sp = []

            torch.cuda.empty_cache()
                
        elif command=='stop_from_gui':
            self.play = False

            index, min_frame = self.find_lowest_frame(self.process_qs)
            if index != -1:
                self.current_frame = min_frame-1   
            
            if self.control['AudioButton'] and self.audio_sp:
                try:
                    self.audio_sp.terminate()
                except Exception:
                    pass
                self.audio_sp = []

            torch.cuda.empty_cache()

        elif command == "record":
            self.record = True
            self.play = True
            self.total_thread_time = 0.0
            self.process_qs = []
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
            
            for i in range(self.parameters['ThreadsSlider']):
                    new_process_q = self.process_q.copy()
                    self.process_qs.append(new_process_q)

            self.timer = time.time()
            frame_width = int(self.capture.get(3))
            frame_height = int(self.capture.get(4))
            self.record_size = (frame_width, frame_height)

            self.start_time = float(self.capture.get(cv2.CAP_PROP_POS_FRAMES) / float(self.fps))            
            
            self.file_name = os.path.splitext(os.path.basename(self.target_video))
            base_filename =  self.file_name[0]+"_"+str(time.time())[:10]
            self.output = os.path.join(self.saved_video_path, base_filename)
            self.temp_file = self.output+"_temp"+self.file_name[1]  
            
            if self.parameters['RecordTypeTextSel']=='FFMPEG':
                args =  ["ffmpeg", 
                        '-hide_banner',
                        '-loglevel',    'error',
                        "-an",       
                        "-f",           "rawvideo",
                        "-pixel_format","rgb24",
                        "-video_size",  str(frame_width)+"x"+str(frame_height),
                        "-framerate",   str(self.fps),
                        "-i",           "pipe:0",
                        "-vf",          "format=yuvj420p",
                        "-c:v",         "libx264",
                        "-preset",      "veryfast",
                        "-crf",         str(self.parameters['VideoQualSlider']),
                        "-r",           str(self.fps),
                        "-s",           str(frame_width)+"x"+str(frame_height),
                        self.temp_file]  

                self.sp = subprocess.Popen(args, stdin=subprocess.PIPE,
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            
            elif self.parameters['RecordTypeTextSel']=='OPENCV':    
                size = (frame_width, frame_height)
                self.sp = cv2.VideoWriter(self.temp_file,  cv2.VideoWriter_fourcc(*'mp4v') , self.fps, size) 
      
    def process(self):
        if self.play == True and self.is_video_loaded == True:
            for item in self.process_qs:
                if item['Status'] == 'clear' and self.current_frame < self.video_frame_total:
                    item['Thread'] = threading.Thread(target=self.thread_video_read, args = [self.current_frame]).start()
                    item['FrameNumber'] = self.current_frame
                    item['Status'] = 'started'
                    item['ThreadTime'] = time.time()

                    self.current_frame += 1
                    break
          
        else:
            self.play = False

        time_diff = time.time() - self.frame_timer

        if not self.record and time_diff >= 1.0/float(self.fps) and self.play:

            index, min_frame = self.find_lowest_frame(self.process_qs)

            if index != -1:
                if self.process_qs[index]['Status'] == 'finished':
                    temp = [self.process_qs[index]['ProcessedFrame'], self.process_qs[index]['FrameNumber']]
                    self.frame_q.append(temp)

                    self.fps_average.append(1.0/time_diff)
                    if len(self.fps_average) >= floor(self.fps):
                        fps = round(np.average(self.fps_average), 2)
                        msg = "%s fps, %s process time" % (fps, round(self.process_qs[index]['ThreadTime'], 4))
                        self.fps_average = []

                    if self.process_qs[index]['FrameNumber'] >= self.video_frame_total-1 or self.process_qs[index]['FrameNumber'] == self.stop_marker:
                        self.play_video('stop')
                        
                    self.process_qs[index]['Status'] = 'clear'
                    self.process_qs[index]['Thread'] = []
                    self.process_qs[index]['FrameNumber'] = []
                    self.process_qs[index]['ThreadTime'] = []
                    self.frame_timer += 1.0/self.fps
                    
        elif self.record:
           
            index, min_frame = self.find_lowest_frame(self.process_qs)           
            
            if index != -1:

                if self.process_qs[index]['Status'] == 'finished':
                    image = self.process_qs[index]['ProcessedFrame']  
                    
                    if self.parameters['RecordTypeTextSel']=='FFMPEG':
                        raw = image
                        width, height = self.record_size
                        if raw.shape[1] != width or raw.shape[0] != height:
                            raw = cv2.resize(raw, (width, height))
                        self.sp.stdin.write(np.ascontiguousarray(raw, dtype=np.uint8).tobytes())

                    elif self.parameters['RecordTypeTextSel']=='OPENCV':
                        self.sp.write(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

                    temp = [image, self.process_qs[index]['FrameNumber']]
                    self.frame_q.append(temp)

                    if self.process_qs[index]['FrameNumber'] >= self.video_frame_total-1 or self.process_qs[index]['FrameNumber'] == self.stop_marker or self.play == False:
                        self.play_video("stop")
                        stop_time = float(self.capture.get(cv2.CAP_PROP_POS_FRAMES) / float(self.fps))
                        if stop_time == 0:
                            stop_time = float(self.video_frame_total) / float(self.fps)
                        
                        if self.parameters['RecordTypeTextSel']=='FFMPEG':
                            self.sp.stdin.close()
                            self.sp.wait()
                        elif self.parameters['RecordTypeTextSel']=='OPENCV':    
                            self.sp.release()

                        orig_file = self.target_video
                        final_file = self.output+self.file_name[1]
                        print("adding audio...")    
                        args = ["ffmpeg",
                                '-hide_banner',
                                '-loglevel',    'error',
                                "-i", self.temp_file,
                                "-ss", str(self.start_time), "-to", str(stop_time), "-i",  orig_file,
                                "-c",  "copy",
                                "-map", "0:v:0", "-map", "1:a:0?",
                                "-shortest",
                                final_file]
                        
                        four = subprocess.run(args,
                                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                        if four.returncode != 0:
                            print('[Rope-龙] 音轨合成失败（返回码 %s），保留无声视频' % four.returncode)
                        try:
                            if os.path.exists(self.temp_file):
                                os.remove(self.temp_file)
                        except Exception as e:
                            print('[Rope-龙] 临时文件清理失败:', repr(e))

                        timef= time.time() - self.timer 
                        self.record = False
                        print('Video saved as:', final_file)
                        msg = "Total time: %s s." % (round(timef,1))
                        print(msg)

                        
                    self.total_thread_time = []
                    self.process_qs[index]['Status'] = 'clear'
                    self.process_qs[index]['FrameNumber'] = []
                    self.process_qs[index]['Thread'] = []
                    self.frame_timer = time.time()
    def thread_video_read(self, frame_number):
        with lock:
            success, target_image = self.capture.read()

        if success:
            target_image = cv2.cvtColor(target_image, cv2.COLOR_BGR2RGB)
            if not self.control['SwapFacesButton']:
                temp = [target_image, frame_number]

            else:
                try:
                    swapped = self.swap_video(target_image, frame_number, True)
                    temp = [swapped, frame_number]
                except Exception as e:
                    import traceback
                    print('[Rope-龙] 换脸处理异常（该帧使用原图继续）:', repr(e))
                    traceback.print_exc()
                    temp = [target_image, frame_number]

            for item in self.process_qs:
                if item['FrameNumber'] == frame_number:
                    item['ProcessedFrame'] = temp[0]
                    item['Status'] = 'finished'
                    item['ThreadTime'] = time.time() - item['ThreadTime']
                    break




    def swap_video(self, target_image, frame_number, use_markers):
        parameters = self.parameters.copy()
        control = self.control.copy()
        
        if self.markers and use_markers:
            temp=[]
            for i in range(len(self.markers)):
                temp.append(self.markers[i]['frame'])
            idx = bisect.bisect(temp, frame_number) - 1
            if idx < 0:
                idx = 0
            parameters = self.markers[idx]['parameters'].copy()
        
        img = torch.from_numpy(target_image.astype('uint8')).to('cuda')
        img = img.permute(2,0,1)
        
        img_x = img.size()[2]
        img_y = img.size()[1]
        
        if img_x<512 and img_y<512:
            if img_x <= img_y:
                img = self.get_resize((int(512*img_y/img_x), 512), True)(img)
            else:
                img = self.get_resize((512, int(512*img_x/img_y)), True)(img)

        elif img_x<512:
            img = self.get_resize((int(512*img_y/img_x), 512), True)(img)

        elif img_y<512:
            img = self.get_resize((512, int(512*img_x/img_y)), True)(img)

        if parameters['OrientSwitch']:
            img = v2.functional.rotate(img, angle=parameters['OrientSlider'], interpolation=v2.InterpolationMode.BILINEAR, expand=True)

        ret = self.get_face_candidates(img, frame_number, parameters)

        if ret:
            for fface in ret:
                for found_face in self.found_faces:
                    sim = self.findCosineDistance(fface[1], found_face["Embedding"])
                    if sim>=float(parameters["ThresholdSlider"]) and found_face["SourceFaceAssignments"]:
                        s_e = found_face["AssignedEmbedding"]
                        img = self.func_w_test("swap_video", self.swap_core, img, fface[0], s_e, parameters, control)
                    
            img = img.permute(1,2,0)
            if not control['MaskViewButton'] and parameters['OrientSwitch']:
                img = img.permute(2,0,1)
                img = transforms.functional.rotate(img, angle=-parameters['OrientSlider'], expand=True)
                img = img.permute(1,2,0)

        else:
            img = img.permute(1,2,0)
            if parameters['OrientSwitch']:
                img = img.permute(2,0,1)
                img = v2.functional.rotate(img, angle=-parameters['OrientSlider'], interpolation=v2.InterpolationMode.BILINEAR, expand=True)
                img = img.permute(1,2,0)
        
        if self.perf_test:
            print('------------------------')  
        
        if img_x <512 or img_y < 512:
            img = img.permute(2,0,1)
            img = self.get_resize((img_y, img_x), True)(img)
            img = img.permute(1,2,0)
            

        img = img.cpu().numpy()  


        
        return img.astype(np.uint8)

    def get_resize(self, size, antialias=False):
        key = (size[0], size[1], antialias)
        transform = self.resize_cache.get(key)
        if transform is None:
            transform = v2.Resize(size, interpolation=v2.InterpolationMode.BILINEAR, antialias=antialias)
            self.resize_cache[key] = transform
        return transform

    def get_blur(self, radius, sigma):
        key = (radius, sigma)
        transform = self.blur_cache.get(key)
        if transform is None:
            transform = transforms.GaussianBlur(radius, sigma)
            self.blur_cache[key] = transform
        return transform

    def clear_caches(self):
        with self.detect_lock:
            self.detect_cache.clear()
            self.detect_cache_key = None
        self.lab_cache.clear()

    def get_face_candidates(self, img, frame_number, parameters):
        detect_key = (parameters['DetectTypeTextSel'], parameters['DetectScoreSlider'])
        with self.detect_lock:
            if detect_key != self.detect_cache_key:
                self.detect_cache.clear()
                self.detect_cache_key = detect_key
            cached = None
            if frame_number % self.detect_interval:
                cached = self.detect_cache.get(frame_number - 1)
            if cached is not None:
                return cached

        kpss = self.func_w_test("detect", self.models.run_detect, img, parameters['DetectTypeTextSel'], max_num=20, score=parameters['DetectScoreSlider']/100.0)
        ret = []
        for face_kps in kpss:
            face_emb, _ = self.func_w_test('recognize', self.models.run_recognize, img, face_kps)
            ret.append([face_kps, face_emb])

        with self.detect_lock:
            self.detect_cache[frame_number] = ret
            if len(self.detect_cache) > 8:
                for old in sorted(self.detect_cache)[:-8]:
                    del self.detect_cache[old]
        return ret

    def findCosineDistance(self, vector1, vector2):
        cos_dist = 1.0 - np.dot(vector1, vector2)/(np.linalg.norm(vector1)*np.linalg.norm(vector2))

        return 100.0-cos_dist*50.0



    def func_w_test(self, name, func, *args, **argsv):
        timing = time.time()
        result = func(*args, **argsv)
        if self.perf_test:
            print(name, round(time.time()-timing, 5), 's')
        return result

    def swap_core(self, img, kps, s_e, parameters, control):
        try:
            from rope import Compat
        except ImportError:
            import Compat

        swapper_info = Compat.get_swapper_info(getattr(self.models, 'swapper_name', 'inswapper_128_fp32'))

        template = Compat.get_warp_template(swapper_info['template'])
        dst = template * 512.0
        
        if parameters['FaceAdjSwitch']:
            dst[:,0] += parameters['KPSXSlider']
            dst[:,1] += parameters['KPSYSlider']
            dst[:,0] -= 255
            dst[:,0] *= (1+parameters['KPSScaleSlider']/100)
            dst[:,0] += 255
            dst[:,1] -= 255
            dst[:,1] *= (1+parameters['KPSScaleSlider']/100)
            dst[:,1] += 255

        tform = trans.SimilarityTransform()
        tform.estimate(kps, dst) 

        t512 = self.get_resize((512, 512))
        t256 = self.get_resize((256, 256))
        t128 = self.get_resize((128, 128))

        original_face_512 = v2.functional.affine(img, tform.rotation*57.2958, (tform.translation[0], tform.translation[1]) , tform.scale, 0, center = (0,0), interpolation=v2.InterpolationMode.BILINEAR )
        original_face_512 = v2.functional.crop(original_face_512, 0,0, 512, 512)
        original_face_256 = t256(original_face_512)
        original_face_128 = t128(original_face_256)

        model_size = swapper_info['size']

        latent = torch.from_numpy(self.models.calc_swapper_latent(s_e)).float().to('cuda')

        dim = 1
        if parameters['SwapperTypeTextSel'] == '128':
            dim = 1
            input_face_affined = original_face_128
        elif parameters['SwapperTypeTextSel'] == '256':
            dim = 2
            input_face_affined = original_face_256
        elif parameters['SwapperTypeTextSel'] == '512':
            dim = 4
            input_face_affined = original_face_512

        if model_size == 256:
            if dim == 1:
                dim = 1
                input_face_affined = original_face_256
            elif dim == 2:
                dim = 1
                input_face_affined = original_face_256
            elif dim == 4:
                dim = 2
                input_face_affined = original_face_512

        if parameters['FaceAdjSwitch']:
            input_face_affined = v2.functional.affine(input_face_affined, 0, (0, 0), 1 + parameters['FaceScaleSlider'] / 100, 0, center=(input_face_affined.size(-1)-1, input_face_affined.size(-2)-1), interpolation=v2.InterpolationMode.BILINEAR)

        itex = 1
        if parameters['StrengthSwitch']:
            itex = ceil(parameters['StrengthSlider'] / 100.)

        output_size = int(model_size * dim)
        output = torch.zeros((output_size, output_size, 3), dtype=torch.float32, device='cuda')
        input_face_affined = input_face_affined.permute(1, 2, 0)
        input_face_affined = torch.div(input_face_affined, 255.0)

        for k in range(itex):
            for j in range(dim):
                for i in range(dim):
                    input_face_disc = input_face_affined[j::dim,i::dim]
                    input_face_disc = input_face_disc.permute(2, 0, 1)
                    input_face_disc = torch.unsqueeze(input_face_disc, 0).contiguous()

                    swapper_output = torch.empty((1,3,model_size,model_size), dtype=torch.float32, device='cuda').contiguous()
                    self.models.run_swapper(input_face_disc, latent, swapper_output)

                    swapper_output = torch.squeeze(swapper_output)
                    swapper_output = swapper_output.permute(1, 2, 0)


                    output[j::dim, i::dim] = swapper_output.clone()
            prev_face = input_face_affined.clone()
            input_face_affined = output.clone()
            output = torch.mul(output, 255)
            output = torch.clamp(output, 0, 255)


        output = output.permute(2, 0, 1)


        swap = t512(output)

        if parameters['StrengthSwitch']:
            if itex == 0:
                swap = original_face_512.clone()
            else:
                alpha = np.mod(parameters['StrengthSlider'], 100)*0.01
                if alpha==0:
                    alpha=1

                prev_face = torch.mul(prev_face, 255)
                prev_face = torch.clamp(prev_face, 0, 255)
                prev_face = prev_face.permute(2, 0, 1)
                prev_face = t512(prev_face)
                swap = torch.mul(swap, alpha)
                prev_face = torch.mul(prev_face, 1-alpha)
                swap = torch.add(swap, prev_face)





        
        if parameters.get('ColorTransferSwitch', False):
            swap = self.apply_color_transfer(swap, original_face_512, parameters.get('ColorTransferSlider', 100) / 100.0)

        if parameters['ColorSwitch']:
            swap = torch.unsqueeze(swap,0)
            swap = v2.functional.adjust_gamma(swap, parameters['ColorGammaSlider'], 1.0)
            swap = torch.squeeze(swap)
            swap = swap.permute(1, 2, 0).type(torch.float32)

            del_color = torch.tensor([parameters['ColorRedSlider'], parameters['ColorGreenSlider'], parameters['ColorBlueSlider']], device=device)
            swap += del_color
            swap = torch.clamp(swap, min=0., max=255.)
            swap = swap.permute(2, 0, 1).type(torch.uint8)        

        border_mask = torch.ones((128, 128), dtype=torch.float32, device=device)
        border_mask = torch.unsqueeze(border_mask,0)
        
        top = parameters['BorderTopSlider']
        left = parameters['BorderSidesSlider']
        right = 128-parameters['BorderSidesSlider']
        bottom = 128-parameters['BorderBottomSlider']

        border_mask[:, :top, :] = 0
        border_mask[:, bottom:, :] = 0
        border_mask[:, :, :left] = 0
        border_mask[:, :, right:] = 0

        gauss = self.get_blur(parameters['BorderBlurSlider']*2+1, (parameters['BorderBlurSlider']+1)*0.2)
        border_mask = gauss(border_mask)

        swap_mask = torch.ones((128, 128), dtype=torch.float32, device=device)
        swap_mask = torch.unsqueeze(swap_mask,0)    

        if parameters["DiffSwitch"]:
            mask = self.apply_fake_diff(swap, original_face_512, parameters["DiffSlider"])
            gauss = self.get_blur(parameters['BlendSlider']*2+1, (parameters['BlendSlider']+1)*0.2)
            mask = gauss(mask.type(torch.float32))
            swap = swap*mask + original_face_512*(1-mask)
 
        if parameters["RestorerSwitch"]: 
            swap = self.func_w_test('Restorer', self.apply_restorer, swap, parameters)  
        
            
        if parameters["OccluderSwitch"]:
            mask = self.func_w_test('occluder', self.apply_occlusion , original_face_256, parameters["OccluderSlider"])
            mask = t128(mask)  
            swap_mask = torch.mul(swap_mask, mask)


        if parameters.get('XSegSwitch', False) and os.path.isfile(Compat.model_path('xseg_3.onnx')):
            mask = self.func_w_test('xseg', self.apply_xseg, original_face_256)
            swap_mask = torch.mul(swap_mask, t128(mask))

        if parameters["FaceParserSwitch"]:
            mask = self.apply_face_parser(swap, parameters["FaceParserSlider"], parameters['MouthParserSlider'])
            mask = t128(mask)
            swap_mask = torch.mul(swap_mask, mask)            
        
        if parameters["CLIPSwitch"]:
            with lock:
                mask = self.func_w_test('CLIP', self.apply_CLIPs, original_face_512, parameters["CLIPTextEntry"], parameters["CLIPSlider"])
            mask = cv2.resize(mask, (128,128))
            mask = torch.from_numpy(mask).to('cuda')
            swap_mask *= mask


        gauss = self.get_blur(parameters['BlendSlider']*2+1, (parameters['BlendSlider']+1)*0.2)
        swap_mask = gauss(swap_mask)
        

        swap_mask = torch.mul(swap_mask, border_mask)
        swap_mask = t512(swap_mask)
        swap = torch.mul(swap, swap_mask)

        if not control['MaskViewButton']:
            IM512 = tform.inverse.params[0:2, :]
            corners = np.array([[0,0], [0,511], [511, 0], [511, 511]])

            x = (IM512[0][0]*corners[:,0] + IM512[0][1]*corners[:,1] + IM512[0][2])
            y = (IM512[1][0]*corners[:,0] + IM512[1][1]*corners[:,1] + IM512[1][2])
            
            left = floor(np.min(x))
            if left<0:
                left=0
            top = floor(np.min(y))
            if top<0: 
                top=0
            right = ceil(np.max(x))
            if right>img.shape[2]:
                right=img.shape[2]            
            bottom = ceil(np.max(y))
            if bottom>img.shape[1]:
                bottom=img.shape[1]   

            swap = v2.functional.pad(swap, (0,0,img.shape[2]-512, img.shape[1]-512))
            swap = v2.functional.affine(swap, tform.inverse.rotation*57.2958, (tform.inverse.translation[0], tform.inverse.translation[1]), tform.inverse.scale, 0,interpolation=v2.InterpolationMode.BILINEAR, center = (0,0) )
            swap = swap[0:3, top:bottom, left:right]
            swap = swap.permute(1, 2, 0)
            
            swap_mask = v2.functional.pad(swap_mask, (0,0,img.shape[2]-512, img.shape[1]-512))
            swap_mask = v2.functional.affine(swap_mask, tform.inverse.rotation*57.2958, (tform.inverse.translation[0], tform.inverse.translation[1]), tform.inverse.scale, 0, interpolation=v2.InterpolationMode.BILINEAR, center = (0,0) )
            swap_mask = swap_mask[0:1, top:bottom, left:right]                        
            swap_mask = swap_mask.permute(1, 2, 0)
            swap_mask = torch.sub(1, swap_mask) 

            img_crop = img[0:3, top:bottom, left:right]
            img_crop = img_crop.permute(1,2,0)            
            img_crop = torch.mul(swap_mask,img_crop)
            
            swap = torch.add(swap, img_crop)
            swap = swap.type(torch.uint8)
            swap = swap.permute(2,0,1)
            img[0:3, top:bottom, left:right] = swap  

        else:
            swap_mask = torch.sub(1, swap_mask)
            
            original_face_512 = torch.mul(swap_mask, original_face_512)
            original_face_512 = torch.add(swap, original_face_512)            
            original_face_512 = original_face_512.type(torch.uint8)
            original_face_512 = original_face_512.permute(1, 2, 0)

            swap_mask = torch.sub(1, swap_mask) 
            swap_mask = torch.cat((swap_mask,swap_mask,swap_mask),0)
            swap_mask = swap_mask.permute(1, 2, 0)

            img = torch.hstack([original_face_512, swap_mask*255])
            img = img.permute(2,0,1)

        return img
        
    def apply_occlusion(self, img, amount):        
        img = torch.div(img, 255)
        img = torch.unsqueeze(img, 0)
        outpred = torch.ones((256,256), dtype=torch.float32, device=device).contiguous()
        
        self.models.run_occluder(img, outpred)        
                
        outpred = torch.squeeze(outpred)
        outpred = (outpred > 0)
        outpred = torch.unsqueeze(outpred, 0).type(torch.float32)
        
        if amount >0:                   
            kernel = torch.ones((1,1,3,3), dtype=torch.float32, device=device)

            for i in range(int(amount)):
                outpred = torch.nn.functional.conv2d(outpred, kernel, padding=(1, 1))       
                outpred = torch.clamp(outpred, 0, 1)
            
            outpred = torch.squeeze(outpred)
            
        if amount <0:      
            outpred = torch.neg(outpred)
            outpred = torch.add(outpred, 1)
            kernel = torch.ones((1,1,3,3), dtype=torch.float32, device=device)

            for i in range(int(-amount)):
                outpred = torch.nn.functional.conv2d(outpred, kernel, padding=(1, 1))       
                outpred = torch.clamp(outpred, 0, 1)
            
            outpred = torch.squeeze(outpred)
            outpred = torch.neg(outpred)
            outpred = torch.add(outpred, 1)
            
        outpred = torch.reshape(outpred, (1, 256, 256)) 
        return outpred         
    
      
    def apply_xseg(self, img):
        img = torch.div(img, 255.0)
        img = img.permute(1, 2, 0)
        img = torch.unsqueeze(img, 0).contiguous()
        outpred = torch.zeros((1, 256, 256, 1), dtype=torch.float32, device=device).contiguous()

        self.models.run_xseg(img, outpred)

        outpred = torch.clamp(outpred, 0, 1)
        outpred = torch.squeeze(outpred).unsqueeze(0)
        gauss = self.get_blur(31, 5.0)
        outpred = gauss(outpred)
        outpred = torch.clamp(outpred, 0.5, 1.0)
        outpred = torch.sub(outpred, 0.5)
        outpred = torch.mul(outpred, 2.0)
        return outpred

    def apply_CLIPs(self, img, CLIPText, CLIPAmount):
        clip_mask = np.ones((352, 352))
        img = img.permute(1,2,0)
        img = img.cpu().numpy()
        transform = transforms.Compose([transforms.ToTensor(),
                                        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]), 
                                        transforms.Resize((352, 352))])
        CLIPimg = transform(img).unsqueeze(0)
        
        if CLIPText != "":
            prompts = CLIPText.split(',')

            with torch.no_grad():
                preds = self.clip_session(CLIPimg.repeat(len(prompts),1,1,1), prompts)[0]

            clip_mask = 1 - torch.sigmoid(preds[0][0])
            for i in range(len(prompts)-1):
                clip_mask *= 1-torch.sigmoid(preds[i+1][0])
            clip_mask = clip_mask.data.cpu().numpy()
            
            thresh = CLIPAmount/100.0
            clip_mask[clip_mask>thresh] = 1.0
            clip_mask[clip_mask<=thresh] = 0.0
        return clip_mask    
        
    def apply_face_parser(self, img, FaceAmount, MouthAmount):

       
        outpred = torch.ones((512,512), dtype=torch.float32, device='cuda').contiguous()
        

        img = torch.div(img, 255)
        img = v2.functional.normalize(img, (0.485, 0.456, 0.406), (0.229, 0.224, 0.225))
        img = torch.reshape(img, (1, 3, 512, 512))
        outpred = torch.empty((1,19,512,512), dtype=torch.float32, device='cuda').contiguous()

        self.models.run_faceparser(img, outpred)

        outpred = torch.squeeze(outpred)
        outpred = torch.argmax(outpred, 0)

        if MouthAmount <0:
            mouth_idxs = torch.tensor([11], device='cuda')
            iters = int(-MouthAmount)

            mouth_parse = torch.isin(outpred, mouth_idxs)
            mouth_parse = torch.clamp(~mouth_parse, 0, 1).type(torch.float32)
            mouth_parse = torch.reshape(mouth_parse, (1, 1, 512, 512))
            mouth_parse = torch.neg(mouth_parse)
            mouth_parse = torch.add(mouth_parse, 1)

            kernel = torch.ones((1, 1, 3, 3), dtype=torch.float32,
                                device='cuda')

            for i in range(iters):
                mouth_parse = torch.nn.functional.conv2d(mouth_parse, kernel,
                                                         padding=(1, 1))
                mouth_parse = torch.clamp(mouth_parse, 0, 1)

            mouth_parse = torch.squeeze(mouth_parse)
            mouth_parse = torch.neg(mouth_parse)
            mouth_parse = torch.add(mouth_parse, 1)
            mouth_parse = torch.reshape(mouth_parse, (1, 512, 512))

        elif MouthAmount >0:
            mouth_idxs = torch.tensor([11,12,13], device='cuda')
            iters = int(MouthAmount)

            mouth_parse = torch.isin(outpred, mouth_idxs)
            mouth_parse = torch.clamp(~mouth_parse, 0, 1).type(torch.float32)
            mouth_parse = torch.reshape(mouth_parse, (1,1,512,512))
            mouth_parse = torch.neg(mouth_parse)
            mouth_parse = torch.add(mouth_parse, 1)

            kernel = torch.ones((1,1,3,3), dtype=torch.float32, device='cuda')

            for i in range(iters):
                mouth_parse = torch.nn.functional.conv2d(mouth_parse, kernel, padding=(1, 1))
                mouth_parse = torch.clamp(mouth_parse, 0, 1)

            mouth_parse = torch.squeeze(mouth_parse)
            mouth_parse = torch.neg(mouth_parse)
            mouth_parse = torch.add(mouth_parse, 1)
            mouth_parse = torch.reshape(mouth_parse, (1, 512, 512))

        else:
            mouth_parse = torch.ones((1, 512, 512), dtype=torch.float32, device='cuda')

        bg_idxs = torch.tensor([0, 14, 15, 16, 17, 18], device=device)
        bg_parse = torch.isin(outpred, bg_idxs)
        bg_parse = torch.clamp(~bg_parse, 0, 1).type(torch.float32)
        bg_parse = torch.reshape(bg_parse, (1, 1, 512, 512))

        if FaceAmount > 0:
            kernel = torch.ones((1, 1, 3, 3), dtype=torch.float32, device=device)

            for i in range(int(FaceAmount)):
                bg_parse = torch.nn.functional.conv2d(bg_parse, kernel, padding=(1, 1))
                bg_parse = torch.clamp(bg_parse, 0, 1)

            bg_parse = torch.squeeze(bg_parse)

        elif FaceAmount < 0:
            bg_parse = torch.neg(bg_parse)
            bg_parse = torch.add(bg_parse, 1)

            kernel = torch.ones((1, 1, 3, 3), dtype=torch.float32, device=device)

            for i in range(int(-FaceAmount)):
                bg_parse = torch.nn.functional.conv2d(bg_parse, kernel, padding=(1, 1))
                bg_parse = torch.clamp(bg_parse, 0, 1)

            bg_parse = torch.squeeze(bg_parse)
            bg_parse = torch.neg(bg_parse)
            bg_parse = torch.add(bg_parse, 1)
            bg_parse = torch.reshape(bg_parse, (1, 512, 512))
        else:
            bg_parse = torch.ones((1,512,512), dtype=torch.float32, device='cuda')

        out_parse = torch.mul(bg_parse, mouth_parse)

        return out_parse

    def apply_bg_face_parser(self, img, FaceParserAmount):

        
        outpred = torch.ones((512,512), dtype=torch.float32, device='cuda').contiguous()

        if FaceParserAmount != 0:
            img = torch.div(img, 255)
            img = v2.functional.normalize(img, (0.485, 0.456, 0.406), (0.229, 0.224, 0.225))
            img = torch.reshape(img, (1, 3, 512, 512))      
            outpred = torch.empty((1,19,512,512), dtype=torch.float32, device=device).contiguous()

            self.models.run_faceparser(img, outpred)

            outpred = torch.squeeze(outpred)
            outpred = torch.argmax(outpred, 0)

            test = torch.tensor([ 0, 14, 15, 16, 17, 18], device=device)
            outpred = torch.isin(outpred, test)
            outpred = torch.clamp(~outpred, 0, 1).type(torch.float32)
            outpred = torch.reshape(outpred, (1,1,512,512))
            
            if FaceParserAmount >0:                   
                kernel = torch.ones((1,1,3,3), dtype=torch.float32, device=device)

                for i in range(int(FaceParserAmount)):
                    outpred = torch.nn.functional.conv2d(outpred, kernel, padding=(1, 1))
                    outpred = torch.clamp(outpred, 0, 1)
                
                outpred = torch.squeeze(outpred)
                
            if FaceParserAmount <0:      
                outpred = torch.neg(outpred)
                outpred = torch.add(outpred, 1)

                kernel = torch.ones((1,1,3,3), dtype=torch.float32, device=device)

                for i in range(int(-FaceParserAmount)):
                    outpred = torch.nn.functional.conv2d(outpred, kernel, padding=(1, 1))
                    outpred = torch.clamp(outpred, 0, 1)
                
                outpred = torch.squeeze(outpred)
                outpred = torch.neg(outpred)
                outpred = torch.add(outpred, 1)

        outpred = torch.reshape(outpred, (1, 512, 512))
        
        return outpred
    

        
    def apply_restorer(self, swapped_face_upscaled, parameters):     
        temp = swapped_face_upscaled
        t512 = self.get_resize((512, 512))
        t256 = self.get_resize((256, 256))
        
        if parameters['RestorerDetTypeTextSel'] == 'Blend' or parameters['RestorerDetTypeTextSel'] == 'Reference':
            if parameters['RestorerDetTypeTextSel'] == 'Blend':
                dst = self.arcface_dst * 4.0
                dst[:,0] += 32.0        

            elif parameters['RestorerDetTypeTextSel'] == 'Reference':
                try:
                    dst = self.models.resnet50(swapped_face_upscaled, score=parameters['DetectScoreSlider']/100.0) 
                except:
                    return swapped_face_upscaled       
            
            tform = trans.SimilarityTransform()
            tform.estimate(dst, self.FFHQ_kps)

            temp = v2.functional.affine(swapped_face_upscaled, tform.rotation*57.2958, (tform.translation[0], tform.translation[1]) , tform.scale, 0, center = (0,0) )
            temp = v2.functional.crop(temp, 0,0, 512, 512)        
        
        temp = torch.div(temp, 255)
        temp = v2.functional.normalize(temp, (0.5, 0.5, 0.5), (0.5, 0.5, 0.5), inplace=False)
        if parameters['RestorerTypeTextSel'] == 'GPEN256':
            temp = t256(temp)
        temp = torch.unsqueeze(temp, 0).contiguous()

        outpred = torch.empty((1,3,512,512), dtype=torch.float32, device=device).contiguous()

        if parameters['RestorerTypeTextSel'] == 'GFPGAN':
            self.models.run_GFPGAN(temp, outpred)            
            
        elif parameters['RestorerTypeTextSel'] == 'CF':
            self.models.run_codeformer(temp, outpred) 
            
        elif parameters['RestorerTypeTextSel'] == 'GPEN256':
            outpred = torch.empty((1,3,256,256), dtype=torch.float32, device=device).contiguous()
            self.models.run_GPEN_256(temp, outpred) 
            
        elif parameters['RestorerTypeTextSel'] == 'GPEN512':
            self.models.run_GPEN_512(temp, outpred) 

        
        outpred = torch.squeeze(outpred)      
        outpred = torch.clamp(outpred, -1, 1)
        outpred = torch.add(outpred, 1)
        outpred = torch.div(outpred, 2)
        outpred = torch.mul(outpred, 255)
        if parameters['RestorerTypeTextSel'] == 'GPEN256':
            outpred = t512(outpred)
            
        if parameters['RestorerDetTypeTextSel'] == 'Blend' or parameters['RestorerDetTypeTextSel'] == 'Reference':
            outpred = v2.functional.affine(outpred, tform.inverse.rotation*57.2958, (tform.inverse.translation[0], tform.inverse.translation[1]), tform.inverse.scale, 0, interpolation=v2.InterpolationMode.BILINEAR, center = (0,0) )

        alpha = float(parameters["RestorerSlider"])/100.0  
        outpred = torch.add(torch.mul(outpred, alpha), torch.mul(swapped_face_upscaled, 1-alpha))

        return outpred        
        
    def apply_fake_diff(self, swapped_face, original_face, DiffAmount):
        swapped_face = swapped_face.permute(1,2,0)
        original_face = original_face.permute(1,2,0)

        diff = swapped_face-original_face
        diff = torch.abs(diff)
        
        fthresh = DiffAmount*2.55
        
        diff[diff<fthresh] = 0
        diff[diff>=fthresh] = 1 
        
        diff = torch.sum(diff, dim=2)
        diff = torch.unsqueeze(diff, 2)
        diff[diff>0] = 1
        
        diff = diff.permute(2,0,1)

        return diff    
    

    
    def apply_color_transfer(self, swapped_face, original_face, strength):
        if strength <= 0:
            return swapped_face

        cache_key = (str(swapped_face.device), swapped_face.shape[1], swapped_face.shape[2])
        cached = self.lab_cache.get(cache_key)
        if cached is None:
            white = torch.tensor([0.95047, 1.0, 1.08883], dtype=torch.float32, device=swapped_face.device)
            rgb_to_xyz = torch.tensor([[0.4124564, 0.3575761, 0.1804375],
                                       [0.2126729, 0.7151522, 0.0721750],
                                       [0.0193339, 0.1191920, 0.9503041]], dtype=torch.float32, device=swapped_face.device)
            xyz_to_rgb = torch.tensor([[3.2404542, -1.5371385, -0.4985314],
                                       [-0.9692660, 1.8760108, 0.0415560],
                                       [0.0556434, -0.2040259, 1.0572252]], dtype=torch.float32, device=swapped_face.device)
            height = swapped_face.shape[1]
            width = swapped_face.shape[2]
            ys = torch.linspace(0.0, 1.0, height, dtype=torch.float32, device=swapped_face.device).view(-1, 1)
            xs = torch.linspace(0.0, 1.0, width, dtype=torch.float32, device=swapped_face.device).view(1, -1)
            weight = torch.exp(-(((xs - 0.5) ** 2) / 0.1152 + ((ys - 0.52) ** 2) / 0.18))
            cached = (white, rgb_to_xyz, xyz_to_rgb, (weight / weight.sum()).unsqueeze(-1))
            self.lab_cache[cache_key] = cached
        white, rgb_to_xyz, xyz_to_rgb, weight = cached
        delta = 6.0 / 29.0

        def to_lab(image):
            rgb = image.permute(1, 2, 0).to(torch.float32) / 255.0
            linear = torch.where(rgb > 0.04045, ((rgb + 0.055) / 1.055).pow(2.4), rgb / 12.92)
            xyz = torch.matmul(linear, rgb_to_xyz.t()) / white
            f = torch.where(xyz > delta ** 3, xyz.clamp_min(0.0).pow(1.0 / 3.0), xyz / (3.0 * delta ** 2) + 4.0 / 29.0)
            lightness = 116.0 * f[..., 1] - 16.0
            green_red = 500.0 * (f[..., 0] - f[..., 1])
            blue_yellow = 200.0 * (f[..., 1] - f[..., 2])
            return torch.stack((lightness, green_red, blue_yellow), dim=-1)

        def to_rgb(lab):
            fy = (lab[..., 0] + 16.0) / 116.0
            fx = fy + lab[..., 1] / 500.0
            fz = fy - lab[..., 2] / 200.0
            f = torch.stack((fx, fy, fz), dim=-1)
            xyz = torch.where(f > delta, f.pow(3), 3.0 * delta ** 2 * (f - 4.0 / 29.0)) * white
            linear = torch.matmul(xyz, xyz_to_rgb.t()).clamp(0.0, 1.0)
            rgb = torch.where(linear > 0.0031308, 1.055 * linear.pow(1.0 / 2.4) - 0.055, 12.92 * linear)
            return (rgb * 255.0).permute(2, 0, 1)

        lab_swap = to_lab(swapped_face)
        lab_ref = to_lab(original_face)

        mean_swap = (lab_swap * weight).sum(dim=(0, 1))
        mean_ref = (lab_ref * weight).sum(dim=(0, 1))
        std_swap = (((lab_swap - mean_swap) ** 2) * weight).sum(dim=(0, 1)).clamp_min(1e-4).sqrt()
        std_ref = (((lab_ref - mean_ref) ** 2) * weight).sum(dim=(0, 1)).clamp_min(1e-4).sqrt()

        matched = (lab_swap - mean_swap) / std_swap * std_ref + mean_ref
        blended = lab_swap + (matched - lab_swap) * float(strength)
        return to_rgb(blended)

    def clear_mem(self):
        self.clear_caches()
        try:
            self.models.delete_models()
        except Exception as exc:
            print('[Rope-龙] 释放显存失败:', repr(exc))

        self.swapper_model = []
        self.input_names = []
        self.output_names = []
        self.input_size = []
