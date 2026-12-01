package backend;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIf;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest
@EnabledIf("backend.testsupport.LocalPostgresGate#available")
class BackendApplicationTests {

	@Test
	void contextLoads() {
	}

}
