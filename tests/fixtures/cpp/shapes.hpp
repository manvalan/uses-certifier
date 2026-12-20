#ifndef SHAPES_HPP
#define SHAPES_HPP

namespace geo {

/**
 * @brief A shape with a width, a height and a colour index.
 */
class Shape {
public:
    int width;
    int height;
    int colour;

    /** @brief Area of the shape in square units. */
    int area() const;
    /** @brief Scales the shape by a factor. */
    void scale(int factor);
};

struct Point {
    int x;
    int y;
};

inline int manhattan(const Point& a, const Point& b) {
    return a.x - b.x + a.y - b.y;
}

}  // namespace geo

#endif
