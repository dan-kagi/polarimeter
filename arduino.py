from pyfirmata import Arduino, util

class Board:
  def __init__(self, port, source_pin, ldr_pin, repetition):
    self.board = Arduino(port)
    self.it = util.Iterator(self.board)
    self.it.start()
    self.source = self.board.get_pin(f'd:{source_pin}:o')
    self.detector = self.board.get_pin(f'a:{ldr_pin}:i')
    self.repetition = repetition

  
  def turn_source_on(self):
    self.source.write(1)
  
  def turn_source_off(self):
    self.source.write(0)

  def __del__(self):
    return

  def read(self):
    total = 0
    for i in range(0, self.repetition):
      signal = str(self.detector.read())
      if signal != None:
        total += float(signal)
    return round(total / self.repetition, 4)

