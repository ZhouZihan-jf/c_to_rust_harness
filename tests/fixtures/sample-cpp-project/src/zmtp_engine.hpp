#ifndef ZMTP_ENGINE_HPP
#define ZMTP_ENGINE_HPP

#include "engine.hpp"

class zmtp_engine_t : public i_engine {
public:
    void plug() override;
};

#endif
