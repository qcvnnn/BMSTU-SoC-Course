"""Run grade-3 manual machine code on the real Verilog SoC, with readable output."""
import re,sys
from run_tests import ROOT,command
if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
data=[int(x,2) for x in (ROOT/'firmware/search_data.bin').read_text().split()]
array,pattern=data[:20],data[32:35]
print('ПЕРВОЕ ЗАДАНИЕ — ПОИСК ПОДСТРОКИ\n',flush=True)
print('Массив из 20 чисел:')
print(' '.join(f'{x:2}' for x in array))
print('Индексы (нумерация с нуля):')
print(' '.join(f'{i:2}' for i in range(20)))
print('\nИщем три числа подряд:',*pattern)
print('\nЗапускаю ручной машинный код на Verilog-процессоре…',flush=True)
(ROOT/'build').mkdir(exist_ok=True)
rtl=[x.relative_to(ROOT).as_posix() for x in (ROOT/'rtl').glob('*.v')]
log=command(['iverilog','-g2012','-s','search_demo_tb','-o','build/search_demo.vvp','sim/search_demo_tb.v']+rtl)
log+=command(['vvp','build/search_demo.vvp'])
(ROOT/'build/search_demo.log').write_text(log)
m=re.search(r'RESULT (\d+) (\d+) (\d+)',log)
if not m:raise RuntimeError(log)
result,instructions,cycles=map(int,m.groups())
expected=next((i for i in range(18) if array[i:i+3]==pattern),65535)
assert result==expected,(result,expected)
if result==65535:print('\nРЕЗУЛЬТАТ: совпадение не найдено.')
else:
 print(f'\nРЕЗУЛЬТАТ: индекс {result} — это {result+1}-й элемент массива.')
 print(' '.join(f'{x:2}' for x in array))
 print(' '*3*result+'^^^^^^^^')
 print(' '*3*result+'найдено здесь')
print(f'\nПроцессор записал {result} в RAM[64] и остановился по HALT.')
print(f'Выполнено команд: {instructions}. Тактов: {cycles}.')
print('Выполнено на Verilog-модели; Python только показывает вход и результат.')
