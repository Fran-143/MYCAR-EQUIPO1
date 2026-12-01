package backend.monitoreo;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.mockito.Mockito.verify;

import jakarta.servlet.FilterChain;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import org.slf4j.MDC;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

class CorrelationIdFilterTest {

    @AfterEach
    void limpiarMdc() {
        MDC.clear();
    }

    @Test
    void generaCorrelationSiFaltaHeader() throws Exception {
        var filter = new CorrelationIdFilter();
        var req = new MockHttpServletRequest();
        var res = new MockHttpServletResponse();
        FilterChain chain = Mockito.mock(FilterChain.class);
        filter.doFilter(req, res, chain);
        verify(chain).doFilter(req, res);
        String header = res.getHeader(CorrelationIdFilter.HEADER);
        assertNotNull(header);
        assertEquals(null, MDC.get(CorrelationIdFilter.MDC_KEY));
    }

    @Test
    void respetaHeaderEntrante() throws Exception {
        var filter = new CorrelationIdFilter();
        var req = new MockHttpServletRequest();
        req.addHeader(CorrelationIdFilter.HEADER, "cid-externo");
        var res = new MockHttpServletResponse();
        FilterChain chain = Mockito.mock(FilterChain.class);
        filter.doFilter(req, res, chain);
        assertEquals("cid-externo", res.getHeader(CorrelationIdFilter.HEADER));
    }
}