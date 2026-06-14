#ifndef ENGINE_HPP
#define ENGINE_HPP

class i_engine {
public:
    virtual ~i_engine() {}
    virtual void plug() = 0;
};

#endif
