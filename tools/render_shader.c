/* SPDX-License-Identifier: GPL-3.0-only */

/* Render one screen from the shipped fragment using macOS OpenGL 3.2. */
#define GL_SILENCE_DEPRECATION
#include <OpenGL/OpenGL.h>
#include <OpenGL/gl3.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { WIDTH = 960, HEIGHT = 315, PARAMS = 16 };

static void require(int condition, const char *message) {
    if (!condition) {
        fprintf(stderr, "%s\n", message);
        exit(1);
    }
}

static char *read_fragment(const char *path) {
    FILE *file = fopen(path, "rb");
    require(file != NULL, "Cannot open fragment shader.");
    require(fseek(file, 0, SEEK_END) == 0, "Cannot seek shader file.");
    long size = ftell(file);
    require(size > 0 && size <= 1024 * 1024, "Expected a GLSL fragment under 1 MiB.");
    rewind(file);
    char *text = calloc((size_t)size + 1, 1);
    require(text && fread(text, 1, (size_t)size, file) == (size_t)size, "Cannot read fragment.");
    fclose(file);
    return text;
}

static GLuint shader(GLenum type, const char *body) {
    GLuint id = glCreateShader(type);
    const char *source[] = {"#version 150\n", body};
    glShaderSource(id, 2, source, NULL);
    glCompileShader(id);
    GLint ok = 0;
    glGetShaderiv(id, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[4096] = {0};
        glGetShaderInfoLog(id, sizeof(log), NULL, log);
        fprintf(stderr, "%s\n", log);
        exit(2);
    }
    return id;
}

static GLuint link_program(const char *fragment) {
    const char *vertex =
        "out vec2 uv;\n"
        "void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);"
        "gl_Position=vec4(uv*2.-1.,0.,1.);}\n";
    GLuint program = glCreateProgram();
    GLuint v = shader(GL_VERTEX_SHADER, vertex), f = shader(GL_FRAGMENT_SHADER, fragment);
    glAttachShader(program, v);
    glAttachShader(program, f);
    glBindFragDataLocation(program, 0, "color");
    glLinkProgram(program);
    GLint ok = 0;
    glGetProgramiv(program, GL_LINK_STATUS, &ok);
    if (!ok) {
        char log[4096] = {0};
        glGetProgramInfoLog(program, sizeof(log), NULL, log);
        fprintf(stderr, "%s\n", log);
        exit(2);
    }
    glDeleteShader(v);
    glDeleteShader(f);
    return program;
}

static void write_ppm(const char *path, const uint8_t *pixels) {
    FILE *output = fopen(path, "wb");
    require(output != NULL, "Cannot write preview.");
    fprintf(output, "P6\n%d %d\n255\n", WIDTH, HEIGHT);
    uint8_t row[WIDTH * 3];
    for (int y = HEIGHT - 1; y >= 0; y--) {
        for (int x = 0; x < WIDTH; x++) {
            for (int c = 0; c < 3; c++) {
                row[3*x + c] = pixels[(y*WIDTH + x)*4 + c];
            }
        }
        require(fwrite(row, 1, sizeof(row), output) == sizeof(row), "Incomplete preview.");
    }
    require(fclose(output) == 0, "Cannot close preview.");
}

int main(int argc, char **argv) {
    require(argc >= 3 && argc <= 6 + PARAMS,
            "Usage: render_shader fragment.glsl output.ppm [time amplitude energy param1 ... param16]");
    float values[3 + PARAMS] = {0};
    for (int i = 3; i < argc; i++) {
        char *end;
        values[i-3] = strtof(argv[i], &end);
        require(end != argv[i] && !*end && isfinite(values[i-3]), "Expected a finite uniform value.");
    }
    CGLPixelFormatAttribute attributes[] = {
        kCGLPFAOpenGLProfile, (CGLPixelFormatAttribute)kCGLOGLPVersion_3_2_Core, 0,
    };
    CGLPixelFormatObj format;
    CGLContextObj context;
    GLint count;
    require(CGLChoosePixelFormat(attributes, &format, &count) == kCGLNoError && count > 0,
            "An OpenGL 3.2 Mac context is unavailable.");
    require(CGLCreateContext(format, NULL, &context) == kCGLNoError
            && CGLSetCurrentContext(context) == kCGLNoError, "Cannot create OpenGL context.");
    CGLReleasePixelFormat(format);

    char *fragment = read_fragment(argv[1]);
    GLuint program = link_program(fragment);
    free(fragment);
    glUseProgram(program);
    GLuint texture, framebuffer, vao;
    glGenTextures(1, &texture);
    glBindTexture(GL_TEXTURE_2D, texture);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, WIDTH, HEIGHT, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
    glGenFramebuffers(1, &framebuffer);
    glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, texture, 0);
    require(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE,
            "Cannot make the screen buffer.");
    glGenVertexArrays(1, &vao);
    glBindVertexArray(vao);
    glViewport(0, 0, WIDTH, HEIGHT);
    glUniform2f(glGetUniformLocation(program, "resolution"), WIDTH, HEIGHT);
    const char *inputs[] = {"time", "amplitude", "energy"};
    for (int i = 0; i < 3; i++) {
        glUniform1f(glGetUniformLocation(program, inputs[i]), values[i]);
    }
    for (int i = 0; i < PARAMS; i++) {
        char label[16];
        snprintf(label, sizeof(label), "param%d", i + 1);
        glUniform1f(glGetUniformLocation(program, label), values[3 + i]);
    }
    uint8_t *pixels = malloc((size_t)WIDTH * HEIGHT * 4);
    require(pixels != NULL, "Cannot allocate frame.");
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glReadPixels(0, 0, WIDTH, HEIGHT, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
    require(glGetError() == GL_NO_ERROR, "Cannot read screen pixels.");
    write_ppm(argv[2], pixels);
    free(pixels);
    CGLSetCurrentContext(NULL);
    CGLReleaseContext(context);
    return 0;
}
