// Écrit les mesures fictives du firmware : rho_mm theta_cdeg psi_mdeg, en binaire.
#include <cstdio>

#include "../../firmware/include/testscene.h"

int main() {
    for (uint32_t n = 0; n < TEST_POINTS; n++) {
        const TestPoint p = testPoint(n);
        const int32_t v[3] = {p.rho_mm, p.theta_cdeg, p.psi_mdeg};
        fwrite(v, sizeof(v), 1, stdout);
    }
    TestReport r{REPORT_MAGIC, 7, 0, 90000, 2}, o;
    uint8_t b[sizeof(r)];
    memcpy(b, &r, sizeof(r));
    return testReportParse(b, sizeof(b), 7, o) && o.points == 90000 &&
                   !testReportParse(b, sizeof(b), 8, o) && !testReportParse(b, 8, 7, o)
               ? 0 : 1;
}
