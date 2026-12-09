// Replay the approved camera/lighting uniform track directly on the GPU.
// The native encoder uses the same OpenGL context and the concert's 60 fps media clock.
//
// Track format: a sequence of commands, each a native-endian int32 header
// {op, a, b, d} followed by an op-specific payload:
//   op 11..14  1..4 float32 uniform components
//   op 15      16 float32 (column-major mat4)
//   op 8       1 int32 vertex count
//   others     no payload
//
// The whole track is validated before the movie is opened, so a truncated or
// malformed track (for example from an interrupted write) never creates output.
// Once the movie is open, every exit path finalizes the encoder so the next call
// starts from a clean writer, and a failed movie is removed.
#import <Foundation/Foundation.h>
#include <OpenGL/gl3.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

extern int startFilm(const char *, int, int);
extern int submitFilmFrame(unsigned int);
extern int endFilm(void);

// Return codes. Callers check for 0; the values identify the failing stage.
enum {
    REPLAY_OK = 0,
    REPLAY_OPEN_FAILED = -1,
    REPLAY_READ_FAILED = -2,
    REPLAY_START_FAILED = -3,
    REPLAY_SUBMIT_FAILED = -4,
    REPLAY_UNKNOWN_OP = -5,
    REPLAY_MALFORMED = -6,
    REPLAY_FINISH_FAILED = -7,
    REPLAY_GL_ERROR = -8,
};

enum { HEADER_BYTES = 16, MAX_FLOATS = 16 };

typedef struct {
    const unsigned char *p, *end;
} Reader;

typedef struct {
    int32_t op, a, b, d;
    int32_t count;          // op 8
    float v[MAX_FLOATS];    // ops 11..15
} Command;

static int take(Reader *r, void *out, size_t n) {
    if ((size_t)(r->end - r->p) < n)
        return 0;
    memcpy(out, r->p, n);
    r->p += n;
    return 1;
}

static int uniformFloats(int32_t op) {
    if (op >= 11 && op <= 14)
        return op - 10;
    return op == 15 ? 16 : 0;
}

// Decode and structurally validate one command. No GL calls happen here.
static int readCommand(Reader *r, Command *c) {
    int32_t header[4];
    if (!take(r, header, sizeof header))
        return REPLAY_MALFORMED;
    c->op = header[0];
    c->a = header[1];
    c->b = header[2];
    c->d = header[3];
    c->count = 0;
    switch (c->op) {
    case 1: // bind framebuffer a, viewport b x d
        return c->b >= 0 && c->d >= 0 ? REPLAY_OK : REPLAY_MALFORMED;
    case 2: // bind texture a to unit b
        return c->b >= 0 ? REPLAY_OK : REPLAY_MALFORMED;
    case 3: case 4: case 5: case 6: case 7: case 9:
        return REPLAY_OK;
    case 8: // draw vertex array a with mode b and program d
        if (!take(r, &c->count, sizeof c->count))
            return REPLAY_MALFORMED;
        return c->count >= 0 ? REPLAY_OK : REPLAY_MALFORMED;
    case 10: case 11: case 12: case 13: case 14: case 15: // program a, location b
        if (c->b < -1)
            return REPLAY_MALFORMED;
        return take(r, c->v, sizeof(float) * uniformFloats(c->op)) ? REPLAY_OK
                                                                     : REPLAY_MALFORMED;
    default:
        return REPLAY_UNKNOWN_OP;
    }
}

static int validateTrack(const unsigned char *bytes, size_t size) {
    Reader r = {bytes, bytes + size};
    Command c;
    size_t frames = 0;
    while (r.p < r.end) {
        int status = readCommand(&r, &c);
        if (status)
            return status;
        frames += c.op == 9;
    }
    return frames ? REPLAY_OK : REPLAY_MALFORMED;
}

static int loadTrack(const char *path, unsigned char **bytes, size_t *size) {
    *bytes = NULL;
    *size = 0;
    FILE *fp = fopen(path, "rb");
    if (!fp)
        return REPLAY_OPEN_FAILED;
    int status = REPLAY_READ_FAILED;
    off_t length = -1;
    if (fseeko(fp, 0, SEEK_END) == 0)
        length = ftello(fp);
    if (length == 0)
        status = REPLAY_MALFORMED;
    if (length > 0 && (uintmax_t)length <= SIZE_MAX && fseeko(fp, 0, SEEK_SET) == 0) {
        unsigned char *data = malloc((size_t)length);
        if (data && fread(data, 1, (size_t)length, fp) == (size_t)length) {
            *bytes = data;
            *size = (size_t)length;
            status = REPLAY_OK;
        } else {
            free(data);
        }
    }
    fclose(fp);
    return status;
}

static void drainGLErrors(void) {
    for (int i = 0; i < 64 && glGetError() != GL_NO_ERROR; i++) {
    }
}

// Track the bound program locally; the first use always binds because the
// caller's GL state is unknown.
static void useProgram(GLuint name, GLuint *current, int *known) {
    if (!*known || *current != name) {
        glUseProgram(name);
        *current = name;
        *known = 1;
    }
}

static int execute(const Command *c, unsigned int output, GLuint *program, int *known) {
    switch (c->op) {
    case 1:
        glBindFramebuffer(GL_FRAMEBUFFER, (GLuint)c->a);
        glViewport(0, 0, c->b, c->d);
        return REPLAY_OK;
    case 2:
        glActiveTexture(GL_TEXTURE0 + (GLenum)c->b);
        glBindTexture(GL_TEXTURE_2D, (GLuint)c->a);
        return REPLAY_OK;
    case 3:
        glActiveTexture(GL_TEXTURE0);
        glBindTexture(GL_TEXTURE_2D, (GLuint)c->a);
        glGenerateMipmap(GL_TEXTURE_2D);
        return REPLAY_OK;
    case 4:
        glDepthMask((GLboolean)(c->a != 0));
        return REPLAY_OK;
    case 5:
        glClearColor(0, 0, 0, 1);
        glClearDepth(1.);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        return REPLAY_OK;
    case 6:
        if (c->b)
            glEnable((GLenum)c->a);
        else
            glDisable((GLenum)c->a);
        return REPLAY_OK;
    case 7:
        glBlendFunc((GLenum)c->a, (GLenum)c->b);
        return REPLAY_OK;
    case 8:
        useProgram((GLuint)c->d, program, known);
        glBindVertexArray((GLuint)c->a);
        glDrawArrays((GLenum)c->b, 0, c->count);
        return REPLAY_OK;
    case 9:
        // Report replay errors against the frame they would corrupt.
        if (glGetError() != GL_NO_ERROR)
            return REPLAY_GL_ERROR;
        if (submitFilmFrame(output))
            return REPLAY_SUBMIT_FAILED;
        // The encoder reports its own failures by return code.
        drainGLErrors();
        return REPLAY_OK;
    }
    useProgram((GLuint)c->a, program, known);
    switch (c->op) {
    case 10: glUniform1i(c->b, c->d); break;
    case 11: glUniform1fv(c->b, 1, c->v); break;
    case 12: glUniform2fv(c->b, 1, c->v); break;
    case 13: glUniform3fv(c->b, 1, c->v); break;
    case 14: glUniform4fv(c->b, 1, c->v); break;
    case 15: glUniformMatrix4fv(c->b, 1, GL_FALSE, c->v); break;
    default: return REPLAY_UNKNOWN_OP;
    }
    return REPLAY_OK;
}

// endFilm can raise if the writer already failed; always release the encoder.
static int finishFilm(void) {
    @try {
        return endFilm() ? REPLAY_FINISH_FAILED : REPLAY_OK;
    } @catch (NSException *e) {
        NSLog(@"Could not finalize replay movie: %@", e);
        return REPLAY_FINISH_FAILED;
    }
}

int playShot(const char *track, const char *dest, int w, int h, unsigned int output) {
    if (!track || !dest || w <= 0 || h <= 0)
        return REPLAY_MALFORMED;
    unsigned char *bytes;
    size_t size;
    int status = loadTrack(track, &bytes, &size);
    if (status == REPLAY_OK)
        status = validateTrack(bytes, size);
    if (status != REPLAY_OK) {
        free(bytes);
        return status;
    }
    if (startFilm(dest, w, h)) {
        free(bytes);
        return REPLAY_START_FAILED;
    }
    drainGLErrors();
    GLint units = 0;
    glGetIntegerv(GL_MAX_COMBINED_TEXTURE_IMAGE_UNITS, &units);
    GLuint program = 0;
    int knownProgram = 0;
    Reader r = {bytes, bytes + size};
    Command c;
    while (status == REPLAY_OK && r.p < r.end) {
        status = readCommand(&r, &c);
        if (status == REPLAY_OK && c.op == 2 && c.b >= units)
            status = REPLAY_MALFORMED;
        if (status == REPLAY_OK)
            status = execute(&c, output, &program, &knownProgram);
    }
    free(bytes);
    int finished = finishFilm();
    if (status == REPLAY_OK)
        status = finished;
    if (status != REPLAY_OK)
        unlink(dest);
    return status;
}
