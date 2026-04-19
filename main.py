import pygame
import moderngl as mgl
import numpy as np
from pyrr import Matrix44

# ============================================================================
# ШЕЙДЕРЫ (OpenGL код)
# ============================================================================
VERTEX_SHADER = """
#version 330
layout (location = 0) in vec3 in_position;
layout (location = 1) in vec3 in_color;
uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
out vec3 v_color;
void main() {
    gl_Position = projection * view * model * vec4(in_position, 1.0);
    v_color = in_color;
}
"""

FRAGMENT_SHADER = """
#version 330
in vec3 v_color;
out vec4 f_color;
void main() {
    f_color = vec4(v_color, 1.0);
}
"""


# ============================================================================
# ГЛАВНЫЙ КЛАСС ДВИЖКА
# ============================================================================
class Ritnik3D:
    def __init__(self):
        print("Инициализация Ritnik 3D Engine...")

        # 1. СОЗДАЁМ ОКНО
        pygame.init()
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,
                                        pygame.GL_CONTEXT_PROFILE_CORE)

        self.width, self.height = 1024, 768
        self.screen = pygame.display.set_mode(
            (self.width, self.height),
            pygame.OPENGL | pygame.DOUBLEBUF
        )
        pygame.display.set_caption("Ritnik 3D Engine - РАБОТАЕТ!")
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)

        print(f"Окно создано: {self.width}x{self.height}")

        # 2. СОЗДАЁМ OPENGL КОНТЕКСТ
        self.ctx = mgl.create_context()
        self.ctx.enable(mgl.DEPTH_TEST)
        print(f"OpenGL {self.ctx.version_code} загружен")

        # 3. ЗАГРУЖАЕМ ШЕЙДЕРЫ
        self.program = self.ctx.program(
            vertex_shader=VERTEX_SHADER,
            fragment_shader=FRAGMENT_SHADER
        )
        # В новой версии ModernGL не нужен .use(), он сам активен

        # 4. СОЗДАЁМ КУБ
        self._create_cube()

        # 5. НАСТРАИВАЕМ КАМЕРУ
        self.camera_pos = np.array([0.0, 2.0, 5.0])
        self.camera_rot = np.array([0.0, 0.0])
        self.camera_speed = 5.0

        # 6. СОЗДАЁМ МАТРИЦЫ
        self._update_matrices()

        print("ДВИЖОК ГОТОВ! Управление: WASD + Мышь, ESC - выход")

    def _create_cube(self):
        """Создаёт 3D куб с цветными гранями"""
        # Вершины куба
        vertices = np.array([
            # Передняя грань (красная)
            -0.5, -0.5, 0.5, 1.0, 0.0, 0.0,
            0.5, -0.5, 0.5, 1.0, 0.0, 0.0,
            0.5, 0.5, 0.5, 1.0, 0.0, 0.0,
            -0.5, 0.5, 0.5, 1.0, 0.0, 0.0,
            # Задняя грань (зелёная)
            -0.5, -0.5, -0.5, 0.0, 1.0, 0.0,
            0.5, -0.5, -0.5, 0.0, 1.0, 0.0,
            0.5, 0.5, -0.5, 0.0, 1.0, 0.0,
            -0.5, 0.5, -0.5, 0.0, 1.0, 0.0,
            # Верхняя грань (синяя)
            -0.5, 0.5, -0.5, 0.0, 0.0, 1.0,
            0.5, 0.5, -0.5, 0.0, 0.0, 1.0,
            0.5, 0.5, 0.5, 0.0, 0.0, 1.0,
            -0.5, 0.5, 0.5, 0.0, 0.0, 1.0,
            # Нижняя грань (жёлтая)
            -0.5, -0.5, -0.5, 1.0, 1.0, 0.0,
            0.5, -0.5, -0.5, 1.0, 1.0, 0.0,
            0.5, -0.5, 0.5, 1.0, 1.0, 0.0,
            -0.5, -0.5, 0.5, 1.0, 1.0, 0.0,
            # Правая грань (пурпурная)
            0.5, -0.5, -0.5, 1.0, 0.0, 1.0,
            0.5, 0.5, -0.5, 1.0, 0.0, 1.0,
            0.5, 0.5, 0.5, 1.0, 0.0, 1.0,
            0.5, -0.5, 0.5, 1.0, 0.0, 1.0,
            # Левая грань (голубая)
            -0.5, -0.5, -0.5, 0.0, 1.0, 1.0,
            -0.5, 0.5, -0.5, 0.0, 1.0, 1.0,
            -0.5, 0.5, 0.5, 0.0, 1.0, 1.0,
            -0.5, -0.5, 0.5, 0.0, 1.0, 1.0,
        ], dtype='f4')

        # Индексы для треугольников (2 треугольника на грань)
        indices = np.array([
            0, 1, 2, 0, 2, 3,  # передняя
            4, 5, 6, 4, 6, 7,  # задняя
            8, 9, 10, 8, 10, 11,  # верхняя
            12, 13, 14, 12, 14, 15,  # нижняя
            16, 17, 18, 16, 18, 19,  # правая
            20, 21, 22, 20, 22, 23  # левая
        ], dtype='i4')

        # Создаём буферы
        self.vbo = self.ctx.buffer(vertices.tobytes())
        self.ibo = self.ctx.buffer(indices.tobytes())

        self.vao = self.ctx.vertex_array(
            self.program,
            [(self.vbo, '3f 3f', 'in_position', 'in_color')],
            self.ibo
        )

        # Позиция куба
        self.cube_pos = np.array([0.0, 0.0, 0.0])
        self.cube_rot = 0.0

    def _update_matrices(self):
        """Обновляет матрицы камеры"""
        # Матрица модели (пока куб один)
        self.model = Matrix44.identity()

        # Матрица вида (камера)
        # Поворот камеры
        cos_y = np.cos(self.camera_rot[1])
        sin_y = np.sin(self.camera_rot[1])
        cos_x = np.cos(self.camera_rot[0])
        sin_x = np.sin(self.camera_rot[0])

        forward = np.array([sin_y * cos_x, -sin_x, cos_y * cos_x])
        right = np.array([cos_y, 0, -sin_y])
        up = np.cross(forward, right)

        # LookAt матрица
        f = forward / np.linalg.norm(forward)
        u = up / np.linalg.norm(up)
        s = np.cross(f, u)

        t = np.array([
            -np.dot(s, self.camera_pos),
            -np.dot(u, self.camera_pos),
            -np.dot(f, self.camera_pos)
        ])

        self.view = np.array([
            [s[0], s[1], s[2], t[0]],
            [u[0], u[1], u[2], t[1]],
            [f[0], f[1], f[2], t[2]],
            [0, 0, 0, 1]
        ], dtype='f4')

        # Матрица проекции (перспектива)
        aspect = self.width / self.height
        fov = 1 / np.tan(70 * 3.14159 / 360)
        far = 100.0
        near = 0.01

        self.proj = np.array([
            [fov / aspect, 0, 0, 0],
            [0, fov, 0, 0],
            [0, 0, (far + near) / (near - far), (2 * far * near) / (near - far)],
            [0, 0, -1, 0]
        ], dtype='f4')

    def handle_input(self, dt):
        """Обрабатывает клавиатуру и мышь"""
        # Движение
        keys = pygame.key.get_pressed()
        speed = self.camera_speed * dt

        # Векторы направления
        cos_y = np.cos(self.camera_rot[1])
        sin_y = np.sin(self.camera_rot[1])
        cos_x = np.cos(self.camera_rot[0])
        sin_x = np.sin(self.camera_rot[0])

        forward = np.array([sin_y * cos_x, -sin_x, cos_y * cos_x])
        right = np.array([cos_y, 0, -sin_y])

        if keys[pygame.K_w]:
            self.camera_pos += forward * speed
        if keys[pygame.K_s]:
            self.camera_pos -= forward * speed
        if keys[pygame.K_a]:
            self.camera_pos -= right * speed
        if keys[pygame.K_d]:
            self.camera_pos += right * speed

        # Поворот мыши
        dx, dy = pygame.mouse.get_rel()
        self.camera_rot[1] += dx * 0.005
        self.camera_rot[0] += dy * 0.005
        self.camera_rot[0] = max(-1.5, min(1.5, self.camera_rot[0]))

    def render(self):
        """Отрисовывает сцену"""
        # Обновляем матрицы камеры
        self._update_matrices()

        # Вращаем куб
        self.cube_rot += 0.02
        cos_r = np.cos(self.cube_rot)
        sin_r = np.sin(self.cube_rot)
        self.model = np.array([
            [cos_r, 0, sin_r, 0],
            [0, 1, 0, 0],
            [-sin_r, 0, cos_r, 0],
            [0, 0, 0, 1]
        ], dtype='f4')

        # Передаём матрицы в шейдер
        self.program['model'].write(self.model.tobytes())
        self.program['view'].write(self.view.tobytes())
        self.program['projection'].write(self.proj.tobytes())

        # Очищаем экран
        self.ctx.clear(0.1, 0.15, 0.2, 1.0)

        # Рисуем куб
        self.vao.render()

        # Меняем буферы
        pygame.display.flip()

    def run(self):
        """ГЛАВНЫЙ ЦИКЛ"""
        clock = pygame.time.Clock()
        running = True

        while running:
            dt = clock.tick(144) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()

            self.handle_input(dt)
            self.render()

        pygame.quit()


# ============================================================================
# ЗАПУСК
# ============================================================================
if __name__ == "__main__":
    engine = Ritnik3D()
    engine.run()