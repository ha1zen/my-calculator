import ast
import math
import operator
from datetime import datetime

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView


class SafeCalculator:
    BIN_OPS = {
        ast.Add: operator.add, ast.Sub: operator.sub,
        ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod,
    }
    UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
    FUNCS = {
        "sin": lambda x: math.sin(math.radians(x)),
        "cos": lambda x: math.cos(math.radians(x)),
        "tan": lambda x: math.tan(math.radians(x)),
        "sqrt": math.sqrt, "log": math.log10, "ln": math.log,
        "abs": abs,
    }
    CONSTANTS = {"pi": math.pi, "e": math.e}

    @classmethod
    def evaluate(cls, expression):
        expression = expression.replace("×", "*").replace("÷", "/")
        expression = expression.replace("^", "**").replace("π", "pi")
        tree = ast.parse(expression, mode="eval")
        return cls._node(tree.body)

    @classmethod
    def _node(cls, node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name) and node.id in cls.CONSTANTS:
            return cls.CONSTANTS[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in cls.BIN_OPS:
            a, b = cls._node(node.left), cls._node(node.right)
            if isinstance(node.op, ast.Pow) and abs(b) > 100:
                raise ValueError("Слишком большая степень")
            result = cls.BIN_OPS[type(node.op)](a, b)
            if not math.isfinite(result) or abs(result) > 1e100:
                raise ValueError("Слишком большой результат")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in cls.UNARY_OPS:
            return cls.UNARY_OPS[type(node.op)](cls._node(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in cls.FUNCS or len(node.args) != 1:
                raise ValueError("Неизвестная функция")
            return cls.FUNCS[name](cls._node(node.args[0]))
        raise ValueError("Некорректное выражение")


class CalculatorApp(App):
    def build(self):
        Window.clearcolor = (0.045, 0.055, 0.09, 1)
        self.expression = ""
        self.memory = 0.0
        self.history = []

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

        title = Label(
            text="SUPER CALCULATOR", size_hint_y=None, height=dp(34),
            color=(0.55, 0.78, 1, 1), bold=True, font_size="20sp"
        )
        root.add_widget(title)

        self.display = Label(
            text="0", size_hint_y=None, height=dp(85),
            color=(1, 1, 1, 1), font_size="32sp",
            halign="right", valign="middle"
        )
        self.display.bind(size=lambda obj, size: setattr(obj, "text_size", size))
        root.add_widget(self.display)

        self.sub_display = Label(
            text="Обычный и научный режим", size_hint_y=None, height=dp(28),
            color=(0.55, 0.68, 0.82, 1), font_size="13sp",
            halign="right", valign="middle"
        )
        self.sub_display.bind(size=lambda obj, size: setattr(obj, "text_size", size))
        root.add_widget(self.sub_display)

        tabs = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        self.basic_button = self.make_button("Обычный", (0.18, 0.42, 0.72, 1))
        self.sci_button = self.make_button("Научный", (0.16, 0.20, 0.30, 1))
        self.basic_button.bind(on_release=lambda *_: self.show_mode(False))
        self.sci_button.bind(on_release=lambda *_: self.show_mode(True))
        tabs.add_widget(self.basic_button)
        tabs.add_widget(self.sci_button)
        root.add_widget(tabs)

        self.grid_holder = BoxLayout()
        root.add_widget(self.grid_holder)
        self.show_mode(False)
        return root

    def make_button(self, text, color):
        btn = Button(
            text=text, background_normal="", background_down="",
            background_color=color, color=(1, 1, 1, 1),
            font_size="18sp", bold=True
        )
        return btn

    def show_mode(self, scientific):
        self.scientific = scientific
        self.basic_button.background_color = (
            (0.18, 0.42, 0.72, 1) if not scientific else (0.16, 0.20, 0.30, 1)
        )
        self.sci_button.background_color = (
            (0.18, 0.42, 0.72, 1) if scientific else (0.16, 0.20, 0.30, 1)
        )
        self.grid_holder.clear_widgets()

        if scientific:
            rows = [
                ["sin(", "cos(", "tan(", "log("],
                ["ln(", "sqrt(", "π", "e"],
                ["(", ")", "^", "⌫"],
                ["MC", "MR", "M+", "M-"],
                ["C", "±", "%", "÷"],
                ["7", "8", "9", "×"],
                ["4", "5", "6", "-"],
                ["1", "2", "3", "+"],
                ["0", ".", "Ans", "="],
            ]
        else:
            rows = [
                ["MC", "MR", "M+", "M-"],
                ["C", "±", "%", "÷"],
                ["7", "8", "9", "×"],
                ["4", "5", "6", "-"],
                ["1", "2", "3", "+"],
                ["0", ".", "⌫", "="],
            ]

        scroll = ScrollView()
        grid = GridLayout(cols=4, spacing=dp(7), padding=dp(2),
                          size_hint_y=None, row_default_height=dp(58),
                          row_force_default=True)
        grid.bind(minimum_height=grid.setter("height"))

        for row in rows:
            for key in row:
                color = (0.24, 0.43, 0.68, 1)
                if key in ["+", "-", "×", "÷", "^", "="]:
                    color = (0.12, 0.58, 0.40, 1)
                elif key in ["C", "⌫"]:
                    color = (0.72, 0.22, 0.27, 1)
                elif key in ["MC", "MR", "M+", "M-", "±", "%"]:
                    color = (0.66, 0.48, 0.16, 1)
                elif key in ["sin(", "cos(", "tan(", "log(", "ln(", "sqrt(", "π", "e", "(", ")"]:
                    color = (0.42, 0.25, 0.62, 1)
                btn = self.make_button(key, color)
                btn.bind(on_release=lambda instance, value=key: self.press(value))
                grid.add_widget(btn)

        scroll.add_widget(grid)
        self.grid_holder.add_widget(scroll)

    def press(self, key):
        if key == "C":
            self.expression = ""
            self.sub_display.text = ""
        elif key == "⌫":
            self.expression = self.expression[:-1]
        elif key == "=":
            self.calculate()
            return
        elif key == "±":
            if self.expression.startswith("-"):
                self.expression = self.expression[1:]
            elif self.expression:
                self.expression = "-" + self.expression
        elif key == "%":
            try:
                value = SafeCalculator.evaluate(self.expression) / 100
                self.expression = self.format_number(value)
            except Exception:
                self.sub_display.text = "Ошибка"
        elif key == "MC":
            self.memory = 0
            self.sub_display.text = "Память очищена"
        elif key == "MR":
            self.expression += self.format_number(self.memory)
        elif key == "M+":
            try:
                self.memory += SafeCalculator.evaluate(self.expression)
                self.sub_display.text = "Добавлено в память"
            except Exception:
                self.sub_display.text = "Ошибка памяти"
        elif key == "M-":
            try:
                self.memory -= SafeCalculator.evaluate(self.expression)
                self.sub_display.text = "Вычтено из памяти"
            except Exception:
                self.sub_display.text = "Ошибка памяти"
        elif key == "Ans":
            if self.history:
                self.expression += str(self.history[-1][1])
        else:
            self.expression += key

        self.display.text = self.expression or "0"

    def calculate(self):
        try:
            result = SafeCalculator.evaluate(self.expression)
            shown = self.format_number(result)
            self.history.append((self.expression, result, datetime.now().strftime("%H:%M")))
            self.sub_display.text = self.expression + " ="
            self.expression = shown
            self.display.text = shown
        except ZeroDivisionError:
            self.sub_display.text = "На ноль делить нельзя"
            self.display.text = "Ошибка"
        except Exception:
            self.sub_display.text = "Проверь выражение"
            self.display.text = "Ошибка"

    @staticmethod
    def format_number(number):
        if isinstance(number, float) and number.is_integer():
            return str(int(number))
        return f"{number:.10g}"


if __name__ == "__main__":
    CalculatorApp().run()
